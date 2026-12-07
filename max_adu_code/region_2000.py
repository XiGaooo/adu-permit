"""Reproduce the Southern California 2000 rules analysis and blinded review."""

import argparse
import csv
import json
import random
import re
from collections import Counter, defaultdict
from pathlib import Path

from classify_adu import open_csv, sha256


COUNTIES = {
    "06025": "Imperial", "06029": "Kern", "06037": "Los Angeles",
    "06059": "Orange", "06065": "Riverside", "06071": "San Bernardino",
    "06073": "San Diego", "06079": "San Luis Obispo", "06083": "Santa Barbara",
    "06111": "Ventura",
}
MONTHS = tuple(f"2000-{month:02d}" for month in range(1, 13))
PERMIT_ID = "BUILDINGPERMITID"
EVIDENCE = ("PROJECTNAME", "DESCRIPTION", "TYPE", "SUBTYPE", "STATUS")
DECISION = "ADU project"
SAMPLE_SIZES = {"Yes": 80, "No": 40}
SAMPLE_SEED = 20261211
DETACHED = {"Detached": "Yes", "Attached": "No", "Unclear": "Unsure", "": "Unsure"}
WORDING = {
    "Second dwelling / D.U.": r"\b(?:second|2nd|secondary)\s+(?:dwell\w*|d\s*\.?\s*u)\b",
    "Second unit": r"\b(?:second|2nd|secondary)\s+unit\b",
    "Second residence / SFD": r"\b(?:second|2nd|secondary)\s+(?:residen\w*|s\.?\s*f\.?\s*d)\b",
    "Mobile or manufactured home": r"\b(?:mobile\s*home|manufactured\s*home|m[ ./-]h)\b",
    "ADU / accessory dwelling": r"\b(?:j?adu|accessory dwelling unit)\b",
    "Accessory apartment": r"\baccessory apartments?\b",
    "Granny house or flat": r"\bgranny\s+(?:house|flat)s?\b",
    "Guest house, quarters or casita": r"\b(?:guest\s*(?:house|quarters)|casita)s?\b",
}
WORDING = {name: re.compile(regex, re.I) for name, regex in WORDING.items()}


def sample(predictions, directory, seed=SAMPLE_SEED):
    """Reservoir-sample uniformly within each stratum, then hide the stratum."""
    rng = random.Random(seed)
    pools = {label: [] for label in SAMPLE_SIZES}
    population = Counter()
    with open_csv(predictions, "r") as source:
        for row in csv.DictReader(source, strict=True):
            label = row[DECISION]
            population[label] += 1
            if label not in pools:
                continue
            pool, limit = pools[label], SAMPLE_SIZES[label]
            if len(pool) < limit:
                pool.append(row)
            elif (slot := rng.randrange(population[label])) < limit:
                pool[slot] = row
    if {label: len(rows) for label, rows in pools.items()} != SAMPLE_SIZES:
        raise ValueError("Too few permits in a sample stratum")
    rows = [row for pool in pools.values() for row in pool]
    random.Random(seed + 1).shuffle(rows)
    if len({row[PERMIT_ID] for row in rows}) != len(rows):
        raise ValueError("Sample contains duplicate permit IDs")

    directory.mkdir(mode=0o700, parents=True, exist_ok=False)
    with (directory / "blind_review.csv").open("w", encoding="utf-8", newline="") as blind, (
        directory / "sample_key.csv"
    ).open("w", encoding="utf-8", newline="") as key:
        masked_writer = csv.writer(blind)
        key_writer = csv.writer(key)
        masked_writer.writerow(("review_id", *EVIDENCE))
        key_writer.writerow(("review_id", PERMIT_ID, DECISION, "ADU type"))
        for index, row in enumerate(rows, start=1):
            review_id = f"S{index:03d}"
            masked_writer.writerow((review_id, *(row.get(field, "") for field in EVIDENCE)))
            key_writer.writerow((review_id, row[PERMIT_ID], row[DECISION], row["ADU type"]))
    (directory / "sampling_manifest.json").write_text(
        json.dumps({"seed": seed, "population": dict(population), "sample_sizes": SAMPLE_SIZES,
                    "predictions_sha256": sha256(predictions)}, indent=2) + "\n", encoding="utf-8"
    )


def load_unique(path, key, *, delimiter=","):
    with path.open(encoding="utf-8-sig", newline="") as stream:
        rows = list(csv.DictReader(stream, delimiter=delimiter, strict=True))
    indexed = {row[key]: row for row in rows}
    if "" in indexed or len(indexed) != len(rows):
        raise ValueError(f"Missing or duplicate {key} in {path.name}")
    return indexed


def reviews(predictions, review_dir, prior_review):
    manifest = json.loads((review_dir / "sampling_manifest.json").read_text(encoding="utf-8"))
    if manifest["predictions_sha256"] != sha256(predictions):
        raise ValueError("Review sample and predictions come from different runs")
    keys = load_unique(review_dir / "sample_key.csv", "review_id")
    notes = load_unique(review_dir / "review_notes.tsv", "review_id", delimiter="\t")
    if keys.keys() != notes.keys() or len({row[PERMIT_ID] for row in keys.values()}) != len(keys):
        raise ValueError("Each sampled permit must have exactly one review")

    prior = load_unique(prior_review, PERMIT_ID) if prior_review else {}
    adjudicated = {
        permit: (row["adu_related"], row["detached"], "prior text review")
        for permit, row in prior.items()
    }
    fresh = {}
    agreement = {label: dict.fromkeys(("Yes", "No", "Unsure"), 0) for label in SAMPLE_SIZES}
    type_agreement = {label: dict.fromkeys(("Yes", "No", "Unsure"), 0) for label in ("Yes", "No", "Unsure")}
    for review_id, row in keys.items():
        note, permit = notes[review_id], row[PERMIT_ID]
        reviewed, detached = note["adu_related"], note["detached"]
        agreement[row[DECISION]][reviewed] += 1
        if reviewed == "Yes" and row[DECISION] == "Yes":
            type_agreement[DETACHED[row["ADU type"]]][detached] += 1
        if reviewed != "Unsure":
            if permit in adjudicated and adjudicated[permit][0] != reviewed:
                raise ValueError("Resolve inconsistent adjudications before summarizing")
            adjudicated[permit] = reviewed, detached, "fresh blinded text review"
        fresh[permit] = row[DECISION]

    if {label: sum(counts.values()) for label, counts in agreement.items()} != SAMPLE_SIZES:
        raise ValueError("The review must retain the original 80/40 sample")
    for reviewed, detached, _ in adjudicated.values():
        if reviewed not in ("Yes", "No") or detached not in ("Yes", "No", "Unsure"):
            raise ValueError("Adjudicated labels must be Yes/No with a valid detached label")
    return manifest, fresh, adjudicated, agreement, type_agreement


def metric(counts):
    total = counts["total"]
    return {
        "total_permits": total,
        "automatic_yes": counts["automatic_yes"],
        "corrected_yes": counts["corrected_yes"],
        "automatic_review": counts["automatic_review"],
        "corrected_review": counts["corrected_review"],
        "corrected_yes_pct": round(100 * counts["corrected_yes"] / total, 6) if total else None,
    }


def summarize(predictions, review_dir, output_dir, prior_review=None, cohort_profile=None):
    manifest, sample_calls, reviewed, sample_matrix, detached_matrix = reviews(predictions, review_dir, prior_review)
    population, transitions, totals, exclusions, attachments = (Counter() for _ in range(5))
    by_month, by_county, by_county_month, by_county_quarter = (defaultdict(Counter) for _ in range(4))
    wording, wording_by_county = Counter(), defaultdict(Counter)
    seen = set()
    columns = (PERMIT_ID, "month", "STATECOUNTYFIPS", "county", "city",
               "automatic_screen_yes_no", "automatic_decision", "adu_related", "needs_review",
               "detached", "confidence", "label_basis")

    output_dir.mkdir(mode=0o700, parents=True, exist_ok=False)
    with open_csv(predictions, "r") as source, open_csv(output_dir / "permit_results.csv.gz", "w") as target:
        writer = csv.writer(target)
        writer.writerow(columns)
        for row in csv.DictReader(source, strict=True):
            fips = row["STATECOUNTYFIPS"].strip().zfill(5)
            if fips not in COUNTIES:
                exclusions["outside_assigned_socal_counties"] += 1
                continue
            month = row["month"]
            if month not in MONTHS:
                exclusions["outside_2000"] += 1
                continue
            effective_month = row.get("EFFECTIVEDATE", "")[:7]
            if effective_month and effective_month != month:
                raise ValueError("Effective date conflicts with the normalized month")
            permit, auto = row[PERMIT_ID], row[DECISION]
            if not permit.strip() or permit in seen:
                raise ValueError("Missing or duplicate permit ID in the reporting cohort")
            seen.add(permit)
            population[auto] += 1
            if permit in sample_calls and sample_calls[permit] != auto:
                raise ValueError("Sample key disagrees with the saved predictions")
            final, detached, basis = auto, DETACHED[row["ADU type"]], "automatic rules"
            if permit in reviewed:
                final, reviewed_detached, basis = reviewed[permit]
                if final == "Yes" and (reviewed_detached != "Unsure" or auto != "Yes"):
                    detached = reviewed_detached
                totals["adjudicated_permits"] += 1
                if final == "Yes":
                    totals["adjudicated_yes"] += 1
            transitions[(auto, final)] += 1
            if final != "Yes":
                detached = "Unsure"
            else:
                attachments[detached] += 1
                scope = f'{row["DESCRIPTION"]} {row["PROJECTNAME"]}'
                county_wording = wording_by_county[fips]
                for phrase, regex in WORDING.items():
                    if regex.search(scope):
                        wording[phrase] += 1
                        county_wording[phrase] += 1
            quarter = f"Q{(int(month[-2:]) - 1) // 3 + 1}"
            groups = (totals, by_month[month], by_county[fips], by_county_month[fips, month],
                      by_county_quarter[fips, quarter])
            for counter in groups:
                counter.update({"total": 1, "automatic_yes": int(auto == "Yes"),
                                "automatic_review": int(auto == "Review"), "corrected_yes": int(final == "Yes"),
                                "corrected_review": int(final == "Review")})
            writer.writerow((permit, month, fips, COUNTIES[fips], row["city"], "Yes" if auto == "Yes" else "No",
                             auto, "" if final == "Review" else final, "Yes" if final == "Review" else "No",
                             detached, "", basis))
    if reviewed.keys() - seen or sample_calls.keys() - seen or dict(population) != manifest["population"]:
        raise ValueError("The reporting cohort differs from the reviewed or sampled cohort")
    quarters = ("Q1", "Q2", "Q3", "Q4")
    cohort = json.loads(cohort_profile.read_text(encoding="utf-8")) if cohort_profile else None
    if cohort and cohort["scoring_rows"] != totals["total"]:
        raise ValueError("The original cohort receipt disagrees with the reporting cohort")
    result = {
        "cohort_source_totals": cohort,
        "reporting_exclusions": dict(exclusions),
        "classification_counts": dict(population),
        "review_adjusted": {
            **metric(totals),
            "adjudicated_permits": totals["adjudicated_permits"],
            "adjudicated_yes": totals["adjudicated_yes"],
            "no_to_yes": transitions["No", "Yes"],
            "yes_to_no": transitions["Yes", "No"],
            "review_to_yes": transitions["Review", "Yes"],
            "review_to_no": transitions["Review", "No"],
            "detached": dict(attachments),
        },
        "spot_check": {"seed": manifest["seed"], "adu_related": sample_matrix, "detached": detached_matrix},
        "monthly": [{"month": month, **metric(by_month[month])} for month in MONTHS],
        "counties": [{
            "fips": fips, "county": name, **metric(by_county[fips]),
            "quarters": {quarter: metric(by_county_quarter[fips, quarter]) for quarter in quarters},
            "wording": dict(wording_by_county[fips].most_common()),
        } for fips, name in COUNTIES.items()],
        "county_months": [
            {"fips": fips, "county": name, "month": month, **metric(by_county_month[fips, month])}
            for fips, name in COUNTIES.items() for month in MONTHS
        ],
        "wording": dict(wording.most_common()),
    }
    (output_dir / "regional_results.json").write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    sample_parser = commands.add_parser("sample", help="Create an 80/40 blinded sample and a private key")
    sample_parser.add_argument("predictions", type=Path)
    sample_parser.add_argument("directory", type=Path)
    sample_parser.add_argument("--seed", type=int, default=SAMPLE_SEED)
    summary_parser = commands.add_parser("summarize", help="Apply adjudications and write public aggregates and a private export")
    summary_parser.add_argument("predictions", type=Path)
    summary_parser.add_argument("review_directory", type=Path)
    summary_parser.add_argument("output_directory", type=Path)
    summary_parser.add_argument("--prior-review", type=Path)
    summary_parser.add_argument("--cohort-profile", type=Path)
    args = parser.parse_args()
    if args.command == "sample":
        sample(args.predictions, args.directory, args.seed)
    else:
        result = summarize(args.predictions, args.review_directory, args.output_directory,
                           args.prior_review, args.cohort_profile)
        print(json.dumps(result["review_adjusted"], indent=2))


if __name__ == "__main__":
    main()
