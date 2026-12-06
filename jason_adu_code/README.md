# ADU permit classifier

Jason, ADU team (Prof. Liang's lab, URAP Fall 2026).

Labels building permits with three questions from the labeling guide:

1. **ADU?** Does the permit involve an ADU or JADU? (Yes / No)
2. **Detached?** Is the ADU its own building? (Yes / No / Unsure)
3. **New ADU?** Does it build or convert a new ADU? (Yes / No / Unsure)

## How it works (two opinions)

| | Rules (`adu_rules.py`) | Model (`adu_model.py`) |
|---|---|---|
| What it is | Hand-written rules from the labeling guide and Xi's abbreviation slides | Logistic regression (scikit-learn) trained on the labeled September 2026 data |
| Reads | Project name, description, type, subtype | Same text, plus job value in price ranges |
| Answers | ADU, detached, new ADU | ADU, detached (new ADU has too few labels to train on) |

- **Final answer = the rules' answer**, because they scored best on September.
- **The model is a second opinion.** When both agree, the answer is very reliable (99.97% correct for ADU on September). When they disagree, a person should check.

## Data (not included)

Permit data stays private, so it is not in this folder. Put the files from the shared Drive in `data/`:

- `data/task1_dataset_2026-09_3labels.csv`: September 2026 permits with the lab's labels (`adu`, `detached`, `new_adu`)
- `data/2026-08--data_….csv`: August 2026 permits (no labels)
- `data/2000/`: the 12 monthly 2000 files

## Setup (once)

    python3 -m pip install -r requirements.txt

## Run

    python3 train_model.py data/task1_dataset_2026-09_3labels.csv
    python3 predict_august.py data/2026-08--data_01c76e6c-020b-c4f8-0042-fa070a7c74a6_668_7_0.csv
    python3 label_august.py           # hand-label the check sheet in the terminal (y / n / ?)
    python3 score_check.py            # score your hand labels against rules and model

`run_rules.py` still works on its own if you only want the rules.

## Final task: year 2000, Northern California (48 counties)

Put the 12 monthly files from the shared Drive (`2000-01--data_….csv.gz` … `2000-12--…`) in `data/2000/`, then:

    python3 train_model.py data/task1_dataset_2026-09_3labels.csv   # trains on Sept 2026 only; no 2000 data
    python3 predict_2000.py data/2000                               # labels every NorCal 2000 permit
    python3 label_check.py results/2000/check_sheet.csv             # hand-check 120 permits (y / n / ?)
    python3 score_2000.py                                           # accuracy, missed wording, corrections
    python3 analyze_2000.py                                         # monthly, county and wording tables

- **County:** `STATECOUNTYFIPS` when present; otherwise the city's usual county, a city written as
  "X COUNTY", or the ZIP's usual county (`counties.py`). Permits with no California county are dropped.
- **Output per permit:** ADU-related (rules), detached (rules), confidence (model probability),
  the model's own answer, and whether they agree, with permit ID, month, county and city.
- **Spot-check (blind, 120 permits):** 80 random rules-ADU calls; 15 the model calls ADU but the rules
  don't; 15 the rules call non-ADU that use older wording (granny, in-law, cottage, studio…);
  10 random non-ADU.
- **Analysis** uses your hand labels as corrections for the permits you checked, plus one pattern fix the
  spot-check found: Sacramento's menu label "New building addition ADU (not a garage conversion…" is cut off
  in the 2000 data, so the rules' menu filter missed it; permits whose only ADU mention is that label are set
  to No (13 more permits). The model and rules themselves are not changed or retrained.
  `python3 analyze_2000.py --no-pattern-fix` skips it.

### Year-2000 results (hand check of 120 permits)

| | Result |
|---|---|
| NorCal permits in 2000 | 504,606 (40 of 48 counties have any records) |
| ADU-related after corrections | 1,415 (0.28%, 2.8 per 1,000 permits) |
| Rules precision (80 random rules-ADU calls) | 74 of 80 = 92% (95% range 85–97%) |
| ADUs the rules missed (groups B + C, scaled up) | about 362 (rough range 141–754) |
| Rules recall (estimated) | about 78% (64–90%), vs 99.5% in September |
| Logistic regression precision / recall (estimated) | 68% / 49%, vs 98.1% / 96.4% in September |
| Detached decided by rules | 16 of 74 real ADUs (the other 58 "Not sure") |

Main reason: 2000 permits say "second unit", "second dwelling", "guest house", "granny" or "mobile home"; in
September 2026, 90% of ADU permits say "ADU" / "accessory dwelling", but only 2% did in 2000.

- Row-level files (`data/`, `results/**/*.csv`, `models/`) stay private and are git-ignored;
  only the summary tables in `results/2000/tables/` are shared.

## September results (test half: 37,197 permits, 1,549 ADUs)

Only 4.2% of permits are ADUs, so we report precision / recall / F1 instead of accuracy
(saying "No" to everything would be 95.8% accurate and find nothing).

| | Precision | Recall | F1 |
|---|---|---|---|
| ADU: rules | 99.4% | 99.5% | 0.994 |
| ADU: model | 98.1% | 96.4% | 0.973 |
| Detached Yes: rules | 96.7% | 95.7% | 0.962 |
| Detached Yes: model | 96.6% | 93.6% | 0.951 |

The rules' detached score is slightly optimistic (the fix came from test-half mistakes; the clean score was about 90% agreement).

## Files

- `adu_rules.py`: the rules
- `adu_model.py`: model inputs and the model
- `train_model.py`: trains on September, scores on the test half, saves `models/`
- `predict_august.py`: labels August, prints checks, makes the hand-check sheet
- `label_august.py`: terminal tool to hand-label the August check sheet
- `score_check.py`: scores your hand check
- `run_rules.py`: rules only
- `results/aug_*.csv` (private, not included): August predictions, hand-check sheet and answer key
- `counties.py`: the 58 California county codes and how each permit gets a county
- `predict_2000.py`, `label_check.py`, `score_2000.py`, `analyze_2000.py`: the year-2000 task (above)
- `results/2000/*.csv` (private, not included): row-level predictions, the 120-permit check sheet, answer key and corrections
- `results/2000/tables/*.csv` (included): summary tables, counts only
