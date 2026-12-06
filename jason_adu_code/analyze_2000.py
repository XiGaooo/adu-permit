"""
Analyze the year-2000 Northern California ADU permits: monthly patterns, county differences, wording.

    python3 analyze_2000.py

Uses results/2000/norcal_2000_predictions.csv.gz and norcal_2000_adu_candidates.csv (from predict_2000.py).
If results/2000/corrections.csv exists (from score_2000.py), your hand labels replace the rules' answers
for the permits you checked ("corrected ADU permits"). Run it again after the spot-check.

One pattern fix from the spot-check is also applied (the model itself is NOT changed or retrained):
Sacramento's permit-type menu "New building addition ADU (not a garage conversion..." is cut off in the
2000 data, so the rules' menu filter missed it. Permits whose only ADU mention is that menu label are
set to No. Turn it off with:  python3 analyze_2000.py --no-pattern-fix

Saves summary tables (counts only, no row-level data) to results/2000/tables/.
"""
import os
import re
import sys

import pandas as pd

import adu_rules

OUT = 'results/2000'
TABLES = f'{OUT}/tables'
SMALL = 10   # counties with fewer ADU-related permits than this are grouped as "Other"
TERMS = {    # how 2000 permits describe a second unit (searched in the project name + description only)
    'second / 2nd unit': r'second(?:ary)? (?:dwelling )?unit|2nd (?:dwelling )?unit',
    'second / 2nd dwelling': r'(?:second|2nd|secondary) dwelling',
    'guest house / cottage': r'guest ?(?:house|cottage|quarters)',
    'granny unit / flat': r'granny',
    'in-law unit': r'in-?\s?law',
    'accessory dwelling / ADU': r'acc?ess?[aeo]ry dwel|\badus?\b',
    'mobile / manufactured home': r'mobile ?home|manufactured|\bmfg\b|\bmh\b',
    'cottage (other)': r'(?<!guest )cottage',
    'over / above garage': r'(?:over|above) (?:the |a |an )?(?:\w+ )?garage',
}
CATCHALL = 'not a garage conversion'   # Sacramento menu label, cut off in the 2000 data


def per1000(n, total):
    v = n / total * 1000
    return v.round(2) if hasattr(v, 'round') else round(v, 2)


if __name__ == '__main__':
    os.makedirs(TABLES, exist_ok=True)
    p = pd.read_csv(f'{OUT}/norcal_2000_predictions.csv.gz', dtype={'BUILDINGPERMITID': str}, low_memory=False)
    cand = pd.read_csv(f'{OUT}/norcal_2000_adu_candidates.csv', dtype={'BUILDINGPERMITID': str}, low_memory=False)
    p['final_adu'], p['final_detached'] = p['adu'], p['detached']

    corr_path = f'{OUT}/corrections.csv'
    if os.path.exists(corr_path):
        c = pd.read_csv(corr_path, dtype={'BUILDINGPERMITID': str}).set_index('BUILDINGPERMITID')
        c = c[c['my_adu'].isin(['Yes', 'No'])]
        hit = p['BUILDINGPERMITID'].isin(c.index)
        p.loc[hit, 'final_adu'] = p.loc[hit, 'BUILDINGPERMITID'].map(c['my_adu'])
        det = p.loc[hit, 'BUILDINGPERMITID'].map(c['my_detached'])
        p.loc[hit, 'final_detached'] = det.where(det.isin(['Yes', 'No', 'Not sure']), p.loc[hit, 'final_detached'])
        print(f'Applied {hit.sum()} hand-checked corrections.')
    else:
        hit = pd.Series(False, index=p.index)
        print('No corrections yet (run score_2000.py after the spot-check). Using the rules\' answers as-is.')

    # Pattern fix: ADU only in Sacramento's cut-off menu label -> No (hand-checked permits keep your answer)
    own = cand.set_index('BUILDINGPERMITID')
    own_words = (own['PROJECTNAME'].fillna('') + ' ' + own['DESCRIPTION'].fillna('')).map(adu_rules.norm)
    menu = (own['TYPE'].fillna('') + ' ' + own['SUBTYPE'].fillna('')).str.lower().str.contains(CATCHALL)
    menu_only = set(own.index[menu & ~own_words.str.contains(adu_rules.ADU_RE)])
    if '--no-pattern-fix' not in sys.argv:
        fix = p['BUILDINGPERMITID'].isin(menu_only) & ~hit & (p['final_adu'] == 'Yes')
        p.loc[fix, 'final_adu'] = 'No'
        print(f'Pattern fix: {fix.sum()} more permits set to No (ADU only in Sacramento\'s cut-off menu label; '
              f'{len(menu_only)} such permits in all, the rest were hand-checked).')
    p['final_detached'] = p['final_detached'].replace({'Not sure': 'Unsure'})
    p.loc[p['final_adu'] == 'No', 'final_detached'] = None

    adu = p[p['final_adu'] == 'Yes']
    total = len(p)
    print(f'\n{total:,} NorCal permits in 2000; {len(adu):,} ADU-related ({len(adu) / total:.2%}, '
          f'{per1000(len(adu), total)} per 1,000 permits)')
    print('Detached:', adu['final_detached'].value_counts().to_dict())

    # ---- 1. monthly and quarterly
    p['quarter'] = pd.PeriodIndex(p['month'], freq='M').asfreq('Q').astype(str)
    month = p.groupby('month').agg(all_permits=('BUILDINGPERMITID', 'size'),
                                   adu_permits=('final_adu', lambda s: (s == 'Yes').sum()))
    month['adu_per_1000'] = per1000(month.adu_permits, month.all_permits)
    month.to_csv(f'{TABLES}/monthly.csv')
    print('\nMonthly:\n' + month.to_string())

    # ---- 2. counties (small ones grouped as Other)
    cty = p.groupby(['area', 'county']).agg(all_permits=('BUILDINGPERMITID', 'size'),
                                            adu_permits=('final_adu', lambda s: (s == 'Yes').sum()),
                                            detached=('final_detached', lambda s: (s == 'Yes').sum()))
    cty = cty.reset_index()
    cty['group'] = cty['county'].where(cty['adu_permits'] >= SMALL, 'Other')
    cty['adu_per_1000'] = per1000(cty.adu_permits, cty.all_permits)
    cty.sort_values('adu_permits', ascending=False).to_csv(f'{TABLES}/counties_all.csv', index=False)
    grp = cty.groupby('group')[['all_permits', 'adu_permits', 'detached']].sum()
    grp['adu_per_1000'] = per1000(grp.adu_permits, grp.all_permits)
    grp['share_of_region_adus'] = (grp.adu_permits / grp.adu_permits.sum() * 100).round(1)
    grp = grp.sort_values('adu_permits', ascending=False)
    n_other = (cty['group'] == 'Other').sum()
    grp.to_csv(f'{TABLES}/counties.csv')
    print(f'\nCounties ("Other" = {n_other} counties with fewer than {SMALL} ADU permits):\n' + grp.to_string())
    area = cty.groupby('area')[['all_permits', 'adu_permits', 'detached']].sum()
    area['adu_per_1000'] = per1000(area.adu_permits, area.all_permits)
    area.sort_values('adu_permits', ascending=False).to_csv(f'{TABLES}/areas.csv')
    print('\nAreas:\n' + area.sort_values('adu_permits', ascending=False).to_string())

    p['group'] = p['county'].map(cty.set_index('county')['group'])
    q = p[p.final_adu == 'Yes'].pivot_table(index='group', columns='quarter', values='BUILDINGPERMITID',
                                            aggfunc='size', fill_value=0)
    q = q.loc[grp.index]
    q.to_csv(f'{TABLES}/quarterly_by_county.csv')
    print('\nADU-related permits by quarter:\n' + q.to_string())

    # ---- 3. wording: what people wrote (project name + description), not the county's category labels
    t = adu['BUILDINGPERMITID'].map(own_words).fillna('')
    words = pd.DataFrame({name: t.str.contains(rx, regex=True) for name, rx in TERMS.items()})
    words['ADU only in category label'] = ~t.str.contains(adu_rules.ADU_RE)   # name/description use no ADU term
    words['group'] = p.loc[adu.index, 'group'].values
    overall = (words[list(TERMS) + ['ADU only in category label']].mean() * 100).round(1).sort_values(ascending=False)
    by_cty = (words.groupby('group')[list(TERMS) + ['ADU only in category label']].mean() * 100).round(0).loc[grp.index]
    by_cty.insert(0, 'adu_permits', grp['adu_permits'])
    overall.to_csv(f'{TABLES}/wording_overall.csv', header=['pct_of_adu_permits'])
    by_cty.to_csv(f'{TABLES}/wording_by_county.csv')
    print('\nWording (% of ADU-related permits using each term):\n' + overall.to_string())
    print('\nBy county (%):\n' + by_cty.to_string())
    print(f'\nSaved tables to {TABLES}/')
