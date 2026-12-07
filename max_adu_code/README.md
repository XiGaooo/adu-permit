# ADU permit classification research

December 6, 2026

## Executive summary

**Use v1.6 for automatic screening.** The rules make a traceable decision from the permit's work description, title, and categories. On the September replay they found **452 of 459 labeled ADUs** with **zero incorrect automatic Yes calls**. On the August pilot they found **16 of 20** with **zero incorrect Yes calls** among 27 labeled non-ADUs. Use the hybrid and Jason's broader rules to identify additional candidates for review.

**The year-2000 rerun returned 254 automatic Yes calls across 500,444 Southern California permits**, up from 153 with v1.5. The update recovered 74 of 76 reviewed misses and corrected 10 prior Yes calls. External comparisons suggest an order of magnitude of **200–400 new ADU units** in the ten counties. The 254 permit decisions fit that scale. One dwelling can generate several permit records.

## What changed from v1.5 to v1.6

- A permit can qualify when its current scope identifies a main home and a second dwelling. Proposed construction, conversions, planning approvals, and work serving an identified second dwelling count.
- Older forms such as “2nd D.U.,” “second residence,” and “accessory apartment” qualify when the scope or category establishes the accessory dwelling. Examples include a garage conversion to an accessory apartment and foundation work for an identified second manufactured home.
- A dedicated ADU fire-sprinkler revision category supports Yes. A broad category such as “guest quarters” still needs evidence from the work scope.
- Scope checks distinguish ordinary duplex work, address lists, references to separate permits, and plan revisions that removed a second dwelling. A later revision restoring the second dwelling can support Yes.

## What the classifier labels

An ADU-related permit can cover construction, conversion, or direct work on an existing unit, such as a sewer connection. Several permits can describe work on one dwelling. Counting completed units requires matching records to properties and checking completion evidence. The classifier also records attachment type and permit action when the evidence supports them.

The current Python classifier checks these signals before assigning a project label.

| Permit data | Role in the decision |
| --- | --- |
| `DESCRIPTION` and `PROJECTNAME` | A qualifying mention of ADU work supports Yes. The description takes priority for attachment type when both fields give a Yes. |
| `TYPE` and `SUBTYPE` | A dedicated category such as `ADU`, `ADU permit`, or `Accessory dwelling unit` supports Yes. A broader category that lists ADU alongside other work supports Review. |
| `PERMITNUMBER` | An embedded ADU code is a review clue. August includes identifier formats like `ADUxx-xxxx` and `ADUxxxx-xxxx`, with digits masked here. |
| Property identifiers, address, dates, status, and other source fields | The export retains these fields for record lookup, reporting, and checks against the original permit. |

The rules evaluate category clues before routing records with empty text to Review. A dedicated category can establish a Yes even when both text fields are blank. The audit records the reason and evidence for each decision.

## September test

The labeled September file contained 73,587 permit records, about **4.2%** labeled ADU. Related records were grouped by property, address, or repeated descriptions before splitting. The split contained 52,460 training rows, 10,434 validation rows, and 10,693 test rows. Model weights, features, and score cutoffs were selected using training and validation data.

**Text-only ML** learns patterns in the description and title. **Four-field ML** adds the permit type and subtype as categories. **Hybrid ML** adds description rules’ Yes/No, attachment result, flags, and an ADU clue from the title. All three learned the ADU target from the human September labels. The four-field comparison used the same split and tuning procedure as the earlier ML benchmark. Its automatic Yes cutoff was 0.7004 and its No cutoff was 0.1077. Scores between the cutoffs and rows with neither text field went to Review.

![September replay. Rule v1.6 found 452 of 459 labeled ADUs and made zero incorrect Yes calls. Four-field ML found 428 and made three incorrect Yes calls.](figures/september-holdout.png)

| Method | ADUs found | Incorrect Yes | Incorrect No | ADUs in Review | Total Review |
| --- | ---: | ---: | ---: | ---: | ---: |
| **Python rules 1.6** | **452** | **0** | **6** | **1** | **469** |
| Python rules 1.5 and 1.4 | 452 | 0 | 6 | 1 | 469 |
| Title-aware rules 1.3 | 450 | 0 | 6 | 3 | 471 |
| Description-only rules | 426 | 0 | 33 | 0 | 0 |
| Four-field ML | 428 | 3 | 7 | 24 | 550 |
| Text-only ML | 428 | 7 | 3 | 28 | 774 |
| Hybrid ML | 454 | 6 | 3 | 2 | 417 |

Adding the project title recovered **24** of the 33 ADUs missed by the description-only rules. Treating every category mention as an automatic Yes produced **54 incorrect Yes calls**. Using only dedicated categories for automatic Yes in version 1.4 recovered two additional labeled ADUs. One September case informed v1.6's safeguard for address lists, so the final September result is a regression check. [Aggregate results](benchmark_results.json)

## August pilot and review workload

The August file contained 136,723 permits. A reviewer labeled 50 permits without seeing the model decisions. The sample deliberately included likely ADUs, possible misses, ordinary No calls, and Review cases. There were **20 Yes, 27 No, and 3 Unsure** reference labels. The table counts incorrect calls against definite reference labels and includes all 50 permits in the Review totals.

![August pilot. Rule v1.6 found 16 labeled ADUs with zero incorrect Yes calls. The prior rules found 15.](figures/august-pilot.png)

| Method | ADUs found | Incorrect Yes | Incorrect No | ADUs in Review | Total Review |
| --- | ---: | ---: | ---: | ---: | ---: |
| **Python rules 1.6** | **16** | **0** | **1** | **3** | **5** |
| Python rules 1.5 and 1.4 | 15 | 0 | 1 | 4 | 6 |
| Four-field ML | 15 | 2 | 5 | 0 | 5 |
| Hybrid ML | 15 | 1 | 5 | 0 | 5 |

The additional August Yes came from a dedicated ADU fire-sprinkler revision permit. The case informed the category rule, so the 16-of-20 result is a replay of the pilot. The pilot's deliberate sampling of difficult cases also limits its use for estimating month-wide accuracy.

As a separate workload comparison, version 1.4 assigned **6,301 Yes**, **123,079 No**, and **7,343 Review** across the full August file. Of those Review cases, 6,503 lacked both text fields. [Aggregate results](benchmark_results.json)

## Prompted AI diagnostic

One blinded, prompted Codex pass classified 90 permits drawn from a subset of the September test enriched for difficult cases. It found 36 of 42 labeled ADUs and made zero incorrect Yes calls. On those same records the hybrid found 41 and made two incorrect Yes calls. The enriched sample is useful for examining disagreements, such as when the project title names an ADU and the description is about another structure. [Diagnostic results](benchmark_results.json)

## Southern California transfer test, year 2000

The comparison uses the same **500,444** permit IDs from ten Southern California counties, with county assigned from `STATECOUNTYFIPS`. The v1.6 export preserved all **39 source fields**, three derived regional fields, and the original record order. Full-file verification reproduced all labels and audit records.

| Method | Automatic Yes | Automatic No | Review |
| --- | ---: | ---: | ---: |
| September hybrid | 1,504 | 462,027 | 36,913 |
| Jason’s published rules | 1,151 | 499,293 | 0 |
| Python rules 1.3 and 1.4 | 110 | 463,597 | 36,737 |
| Python rules 1.5 | 153 | 463,554 | 36,737 |
| **Python rules 1.6** | **254** | **463,453** | **36,737** |

The v1.6 update promoted **111** records to Yes and corrected **10** prior Yes calls, a net increase of **101**. It recovered **74 of the 76** audited misses and found all **16** supported ADUs in the earlier 120-permit paired review. The two remaining audited misses relied on corroboration from other permits on the parcel. The 76 examples informed the rules, so this replay measures recovery of known cases. The totals describe automatic decisions on the unlabeled 2000 batch.

### Earlier diagnostic sample

In the earlier 120-permit comparison, the hybrid found 11 supported ADU-related permits that the description and title rules missed. The early rules also rejected 12 clear hybrid false positives. That tradeoff led to the later disagreement audit.

![The historical text reviews show 69 ADUs, six non-ADUs, and five unclear cases among 80 rule Yes calls. The hybrid Yes sample had 16 ADUs, 12 non-ADUs, and 52 unclear cases.](figures/socal-2000-spot-checks.png)

The historical spot-check labels were **generated by an assistant** from the permit text and categories with model decisions hidden. The rules had **69 of 75** resolved Yes calls judged ADU-related (**92%**) in a rules-specific sample. The hybrid had **16 of 28** (**57%**) in its separate sample. The unresolved counts were five and 52, respectively. These figures describe the resolved Yes calls in each check. Estimating recall or overall accuracy would require a larger representative No sample and stronger evidence for unclear permits. [Historical spot-check counts](benchmark_results.json)

### Review workload

All **36,737** v1.6 Review records lacked both title and description. The full fields give us lookup leads. **14,825** of these records share an `ATTOMID` with another permit that has text. Check that the linked records describe the same work before using that evidence. [Field coverage and rerun counts](benchmark_results.json)

## Southern California region analysis for December 11

The frozen v1.6 rules screened **500,444 permit records** with no retraining
or changes to the classifier for this run. We joined the ten county names to
the assigned `STATECOUNTYFIPS`, took the month from the effective date, and
kept the source property city and permit ID. Of 1,111,336 records in the
supplied monthly files, 464,237 belonged to other California counties and
146,655 lacked an assignable county FIPS. These records are outside the
Southern California denominator. [Regional aggregates](regional_results.json)

### Fresh 80/40 spot-check

We drew 80 automatic Yes and 40 automatic No records at random within those
groups. A text-based assistant review recorded Yes, No or Unsure from the
permit fields before opening the decision key. Prior determinate reviews
covered 68 of the 120 sampled records. All six unresolved records are
included in the table.

| Automatic call | Sample | Supported ADU | Non-ADU | Unclear |
| --- | ---: | ---: | ---: | ---: |
| Yes | 80 | 79 | 0 | 1 |
| No | 40 | 0 | 35 | 5 |

The positive confirmation rate was **79 of 80 (98.8%)** including the unclear
case, or **79 of 79** among resolved Yes calls. The small random No group
found zero clear misses. This sample size and the assistant review provide
limited evidence on recall and population accuracy.

### Review-corrected results

We applied the determinate judgments from the fresh check and prior text
audits to 485 distinct records. This moved **seven records from No to Yes**,
including the two still missed in the earlier 76-case targeted check. Their
wording included *second residence*, *granny house*, and *in-law building*.
For two, site-preparation or addition text needed corroboration from related
permits on the same parcel. Of the **261 adjusted Yes records**, 234 have a
supporting text review and 27 retain an unverified automatic Yes. The 36,737
Review decisions remain unresolved. Among the 261, detached is Yes for 71,
No for 16, and Unsure for 174. [Regional aggregates](regional_results.json)

![Monthly counts and shares. January led with 33 records. March led by share with 31 of 39,680.](figures/socal-2000-monthly.png)

![County comparisons with all permit denominators. San Diego had 137 of 19,818, while Los Angeles had 17 of 210,817.](figures/socal-2000-counties.png)

January had the most ADU-related records (**33 of 76,827**). March had the
highest share (**31 of 39,680, 0.078%**). San Diego had the most records
(**137 of 19,818, 0.691%**), including 30 to 43 per quarter. Los Angeles had
the largest denominator (**210,817**) and 17 ADU-related records. Missing text
was concentrated in Orange and Ventura, which limits county comparisons.

The most common label was *second dwelling* or *D.U.* (**181 of 261**). It
appeared in 129 San Diego records and 21 San Luis Obispo records. In Riverside,
all 27 adjusted positives used *second unit* and 13 mentioned a mobile or
manufactured home. In Kern, 13 of 16 used *second residence* or *second SFD*.
The literal ADU acronym or accessory dwelling wording appeared in one record.
Wording categories can overlap. [County-by-month, quarterly and wording counts](regional_results.json)

Jason reported **1,415 of 504,606 (0.280%)** for Northern California after
his corrections. Our adjusted Southern California share is **261 of
500,444 (0.052%)**. The regions used different rules, review designs and
cohort coverage, so their shares describe the respective runs. Washington
was assigned to Rene. No Washington result was available at the report
cutoff. [Northern California submission](https://github.com/XiGaooo/adu-permit/pull/1)

### Reproduce the December 11 regional tables

Use the normalized year-2000 source CSV from restricted project storage
with the v1.6 classifier. The private final-analysis bundle contains the
cohort receipt, review inputs and per-permit results. The assistant's
text-review judgments are fixed inputs to the calculation.

```sh
python3 max_adu_code/classify_adu.py socal_2000_full_input.csv v16-predictions.csv.gz \
  --audit v16-audit.csv.gz --summary v16-summary.json
python3 max_adu_code/region_2000.py summarize rules_predictions.csv.gz private-review private-results \
  --prior-review private-review/prior_adjudications.csv --cohort-profile private-review/cohort_profile.json
# Optional fresh review drawn from regenerated predictions.
python3 max_adu_code/region_2000.py sample v16-predictions.csv.gz new-blind-sample
```

For the published analysis, use the saved `rules_predictions.csv.gz` from
the private v1.6 results archive. It is the file matched by the saved review
manifest checksum. A newly generated gzip file may have a different byte
checksum even when its decompressed rows agree. To conduct a new review,
draw a new sample and use its matching predictions, key and notes.

The private export has one row per permit. `automatic_screen_yes_no` is a
binary screen, and `automatic_decision` retains Yes, No or Review.
`adu_related` is blank for unresolved records, with `needs_review=Yes`.
`detached` is Yes, No or Unsure. `confidence` is blank because the frozen
rules do not assign a probability. Figures are generated from public
aggregates with `python3 max_adu_code/plot_benchmarks.py`.

## Outside benchmark for 2000

The Census Building Permits Survey counted **76,919 newly authorized homes** in
the ten Southern California counties in 2000. Applying later local ratios
of formal ADU activity to that housing volume gives an approximate scale
of **200–400 new ADU units**. [Census county data](https://www2.census.gov/econ/bps/County/co2000a.txt)

| Comparison | ADU activity | Housing authorizations | Implied 2000 scale |
| --- | ---: | ---: | ---: |
| Orange County, 2005–2016 | 211 net completed ADUs | 83,771 | 194 |
| City of Los Angeles, 2003–2009 | About 210 second-dwelling permits | 60,845 | 265 |
| City of Los Angeles, 2003–2015 | 591 second-dwelling permits | 113,270 | 401 |

[Orange County housing inventory report](https://www.fullerton.edu/cdr/products/ADU_2005_to_2024_report.pdf#page=2) · [Orange County housing authorizations](https://fred.stlouisfed.org/data/BPPRIV006059) · [Los Angeles planning report](https://cityclerk.lacity.org/onlinedocs/2014/14-0057-S8_misc_1_05-25-2016.pdf#page=6) · [Census place data](https://www2.census.gov/econ/bps/Place/West%20Region/)

![Separate panels show 254 automatic permit Yes calls and three outside scenarios of 194, 265, and 401 new ADU units.](figures/socal-2000-v16.png)

**The 254 Yes calls are within the numerical scale of the outside scenarios.**
The scenarios use later periods and mix completed and permitted units. Local
rules differed in 2000. Some dwellings generate several permit records, and
our definition also includes repairs, utility work, and proposed projects.
The comparisons provide a sense of scale, while permit reviews measure
classification performance. [Calculation inputs and verification](benchmark_results.json)

## Comparison with Jason’s rules

Jason’s Northern California submission reported **1,415 ADU-related permits out of 504,606** after spot-check and menu-label corrections. His rules accept historical wording such as *guest house*, *guest quarters*, *casita*, and *second unit*. His logistic model reads the four main permit fields plus job-value bands and serves as a second opinion. His regional pipeline also assigns counties from city or ZIP when needed. Our Southern California count of 110 used automatic rule decisions and source county codes. [Jason’s submission at the compared commit](https://github.com/XiGaooo/adu-permit/pull/1/commits/b5a7c3326fcdca147244e26955a92de9326598df)

On the **same 500,444 Southern California permits**, Jason’s published rules returned **1,151 Yes**. His rules agreed with all 110 of our automatic Yes calls and added 1,041. The first match was *guest house* or *guesthouse* in the description for 655 of the added cases. Of the 36,737 permits our rules put in Review, Jason’s rules assigned 36,736 No and one Yes. This comparison used both rulesets’ automatic decisions, before any review corrections. [Jason’s rules](https://github.com/XiGaooo/adu-permit/blob/b5a7c3326fcdca147244e26955a92de9326598df/jason_adu_code/adu_rules.py) · [Paired results](benchmark_results.json)

| Same reviewed permits | Labeled ADUs | Found by our rules | Found by Jason’s rules | Incorrect Yes, ours | Incorrect Yes, Jason’s |
| --- | ---: | ---: | ---: | ---: | ---: |
| Shared September test partition, 5,604 permits | 227 | 223 | 225 | 0 | 1 |
| August pilot, 50 permits | 20 | 15 | 17 | 0 | 2 |
| 2000 paired historical review, 120 permits | 16 | 5 | 16 | 0 | 4 |
| 2000 targeted historical wording, 22 permits | 8 | 0 | 0 | 0 | 3 |

The September table uses the intersection of both projects’ test sets. In the 120-permit historical review, Jason’s rules also assigned Yes to **35** of the records the reviewer found unclear. Our rules assigned Yes to **one**. The historical comparison used existing blinded, assistant-generated judgments. The 120-permit sample came from the older hybrid’s decision groups, and the 22-permit sample deliberately looked for historical wording misses. These comparisons describe behavior on the reviewed cases. A representative estimate for the full batch would require sampling the additional candidates. [Paired results and sample counts](benchmark_results.json)

The follow-up audit combined Jason's and the hybrid's calls by permit ID.
There were **1,488 distinct candidates** outside the v1.5 Yes list. In the
**125 Jason-only** cases, permit evidence supported **16 Yes**, **64 No**, and
**45 Unsure**. Forty-four of those records were tract bonus rooms described
under a guest-quarters category. The broader outputs can prioritize review,
with the written scope supplying evidence for the final decision.

The blinded text review and subsequent follow-ups found **76 individually
supported misses**, yielding **217 supported records** when combined with
141 reviewed v1.5 Yes calls. Weighted extrapolation across the screened
groups estimated about **306** records with clear ADU evidence, with an
approximate sampling range of 243–369. Ambiguous records and permits outside
the screen leave the full-cohort total open. These were provisional
assistant judgments supported by the permit record and, in a few cases,
same-parcel evidence. [Aggregate audit results](benchmark_results.json)

## Reproduce the checks

From the repository root, run the rules and verify the output against the input and audit.

```sh
python3 classify_adu.py INPUT.csv.gz deliverables/labeled.csv.gz \
  --audit deliverables/evidence.csv.gz --summary deliverables/summary.json
python3 verify_output.py INPUT.csv.gz deliverables/labeled.csv.gz \
  deliverables/summary.json --audit deliverables/evidence.csv.gz --reclassify \
  --receipt deliverables/verification.json
```

The [ADU research repository](https://github.com/zmaxitaxi/ADU/tree/main/research#reproduce-the-checks)
contains the ML training and benchmark workflow.

The chart inputs are in [benchmark_results.json](benchmark_results.json).
Regenerate the images with `python research/plot_benchmarks.py` in a Python
3.12 environment with Matplotlib installed. Raw permit files, row-level
predictions, reviewer exports, and audit evidence use restricted project
storage outside Git.
