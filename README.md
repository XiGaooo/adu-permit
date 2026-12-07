# adu-permit

## Southern California classifier v1.6

The [v1.6 submission](max_adu_code/README.md) adds evidence-based rules for
planned or existing second dwellings, accessory apartment conversions, and
supporting ADU work. These rules produce auditable Yes, No, and Review labels.
Jason's rules and the hybrid help surface additional candidates for review.

## What changed from v1.5 to v1.6

| Signal | v1.5 | v1.6 |
| --- | --- | --- |
| Older dwelling wording | Narrow rules for work above a garage, certain accessory structures, utilities, renewals, and hardship units | Also reads main-house-plus-second-dwelling plans, sized second dwellings, accessory apartment conversions, and supporting work on an identified second manufactured home |
| Proposed work | Older phrases needed the specific context covered by the narrow rules | An application or plan check can qualify when a supporting action or project scope identifies the second dwelling |
| Permit categories | Dedicated ADU categories can establish Yes | Adds dedicated second-unit conditional-use categories and ADU fire-sprinkler revisions |
| Text about separate work | Basic checks for negation, multifamily work, and scope changes | Expanded checks for unrelated property references, exclusions from the current scope, and later changes such as removal of the unit from the plan |

Both versions read the description, project title, permit type and subtype,
and an ADU clue in the permit number when present. Broader category or
identifier hints and missing text can lead to Review.

| Evaluation | Result |
| --- | --- |
| Historical Southern California rerun, 500,444 permits | 254 Yes, 463,453 No, 36,737 Review |
| August 2026 pilot, 50 reviewed permits | 16 of 20 labeled ADUs found, 0 incorrect Yes calls |
| September 2026 replay | 452 of 459 labeled ADUs found, 0 incorrect Yes calls |

![August pilot. The v1.6 rules found 16 of 20 labeled ADUs with zero incorrect Yes calls.](max_adu_code/figures/august-pilot.png)

One August case informed the rule for dedicated ADU fire-sprinkler revisions.
The pilot result is a regression check and uses the original review labels.

![Historical results. There were 254 automatic Yes calls. Outside scenarios based on later local rates range from 194 to 401 new units.](max_adu_code/figures/socal-2000-v16.png)

The **254 automatic Yes calls** fit the scale of the outside **200–400 new ADU
unit** scenarios. The scenarios apply later local rates to 76,919 housing
authorizations in 2000 across the ten counties. This classifier counts permit
records and includes work on existing ADUs. See the
[outside benchmark and sources](max_adu_code/README.md#outside-benchmark-for-2000).

## December 11 regional results

The unchanged v1.6 rules made **254 automatic Yes** calls. Applying seven
supported corrections from prior text reviews gave **261 ADU-related permit
records** out of **500,444** (**0.052%**). A fresh blinded check supported 79 of
80 sampled Yes calls, with one unclear. Among 40 sampled No calls, 35 were
non-ADU and five were unclear. The checks assess the evidence in permit
records. **36,737** records remain in Review.

![Monthly counts and shares of ADU-related permits in 2000. January had the highest count and March had the highest share.](max_adu_code/figures/socal-2000-monthly.png)

[County and wording results and reproduction commands](max_adu_code/README.md#southern-california-region-analysis-for-december-11)

The public submission includes code, figures, and aggregate results.
Raw permit data, row-level predictions, and review records are private project
files.
