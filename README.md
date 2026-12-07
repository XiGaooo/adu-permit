# adu-permit

## Southern California classifier v1.6

The [v1.6 submission](max_adu_code/README.md) adds evidence-based rules for
planned or existing second dwellings, accessory apartment conversions, and
supporting ADU work. These rules produce auditable Yes, No, and Review labels.
Jason's rules and the hybrid help surface additional candidates for review.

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

The public submission includes code, figures, and aggregate results.
Raw permit data, row-level predictions, and review records are private project
files.
