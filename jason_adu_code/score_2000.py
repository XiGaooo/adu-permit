"""
Score the year-2000 spot-check and save the hand labels as corrections for the analysis.

    python3 score_2000.py

Reads results/2000/check_sheet.csv (your answers) and results/2000/check_key.csv (what the rules and
model said). Answers: Yes / No / Not sure (or y / n / ?). Unlabeled rows are skipped.

Prints:
  - Group A (random rules-ADU calls): how often a rules "ADU" call is right (precision), and detached accuracy
  - Groups B, C, D (permits called non-ADU): how many were really ADUs, scaled up to estimate how many
    ADUs the rules missed in each pool
  - the wording of every permit the rules got wrong, to see what 2000 permits say that 2026 ones don't
Saves results/2000/corrections.csv (your labels, used by analyze_2000.py).
"""
import math

import pandas as pd


def wilson(k, n, z=1.96):
    """95% range for a share k/n (Wilson interval), so small samples show their uncertainty."""
    if n == 0:
        return 0.0, 0.0
    p, d = k / n, 1 + z * z / n
    mid, half = (p + z * z / (2 * n)) / d, z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return max(mid - half, 0.0), min(mid + half, 1.0)


FIX ={'y': 'Yes', 'yes': 'Yes', 'n': 'No', 'no': 'No', '?': 'Not sure', 'not sure': 'Not sure',
       'unsure': 'Not sure'}
tidy = lambda s: s.fillna('').astype(str).str.strip().str.lower().map(lambda v: FIX.get(v, v.title()))

if __name__ == '__main__':
    sheet = pd.read_csv('results/2000/check_sheet.csv', dtype=str, keep_default_na=False)
    key = pd.read_csv('results/2000/check_key.csv', dtype={'BUILDINGPERMITID': str})
    sheet['check_id'] = sheet['check_id'].astype(int)
    d = key.merge(sheet.drop(columns=['BUILDINGPERMITID']), on='check_id')
    d['my_adu'], d['my_detached'] = tidy(d['my_adu']), tidy(d['my_detached'])
    d['detached'] = tidy(d['detached'])            # rules' "Unsure" -> "Not sure", same words as yours
    d = d[d['my_adu'] != '']
    print(f'{len(d)} of {len(sheet)} permits checked by hand\n')

    a = d[d.group.str.startswith('A')]
    if len(a):
        sure = a[a.my_adu != 'Not sure']
        right = (sure.my_adu == 'Yes').sum()
        print(f'A  Rules say ADU (random {len(a)} of {int(a.group_size.iloc[0]):,}):')
        lo, hi = wilson(right, len(sure))
        print(f'   Really ADU-related: {right} of {len(sure)} = {right / max(len(sure), 1):.0%} precision'
              f'   (95% range {lo:.0%}-{hi:.0%}; {(a.my_adu == "Not sure").sum()} not sure)')
        print(f'   Model agreed on {(a.model_adu == "Yes").sum()} of {len(a)}; '
              f'on the real ADUs it said Yes for {((a.my_adu == "Yes") & (a.model_adu == "Yes")).sum()}'
              f' of {(a.my_adu == "Yes").sum()}')
        yes = a[(a.my_adu == 'Yes') & (a.my_detached != '')]
        if len(yes):
            decided = yes[yes.detached != 'Not sure']
            print(f'   Detached: rules match you on {(yes.detached == yes.my_detached).sum()} of {len(yes)}'
                  f'   (you said {yes.my_detached.value_counts().to_dict()})')
            print(f'     rules gave Yes/No on {len(decided)} of {len(yes)} and matched you on '
                  f'{(decided.detached == decided.my_detached).sum()}; they said Not sure on '
                  f'{len(yes) - len(decided)}, where you decided {(yes[yes.detached == "Not sure"].my_detached != "Not sure").sum()}')
            print('     ' + pd.crosstab(yes.detached, yes.my_detached, rownames=['rules'],
                                         colnames=['you']).to_string().replace('\n', '\n     '))
        print()

    pools = {}
    for g in ['B', 'C', 'D']:
        x = d[d.group.str.startswith(g)]
        if not len(x):
            continue
        size = int(x.group_size.iloc[0])
        found = (x.my_adu == 'Yes').sum()
        lo, hi = wilson(found, len(x))
        pools[g] = (found / len(x) * size, lo * size, hi * size)
        print(f'{x.group.iloc[0]}  ({len(x)} checked of {size:,}):  {found} were really ADUs'
              f' ({(x.my_adu == "Not sure").sum()} not sure)  -> about {pools[g][0]:,.0f} missed ADUs in this pool'
              f'  (95% range {pools[g][1]:,.0f}-{pools[g][2]:,.0f})')
    bc = [pools[g] for g in 'BC' if g in pools]
    print(f'\nEstimated ADU-related permits the rules missed (groups B + C): about {sum(v[0] for v in bc):,.0f}'
          f'  (rough range {sum(v[1] for v in bc):,.0f}-{sum(v[2] for v in bc):,.0f})')
    if 'D' in pools:
        print('  Group D (random non-ADU) found none; 10 random permits out of ~500,000 can only show that'
              ' misses outside the older-wording pool are rare, not count them.')

    wrong = d[((d.adu == 'Yes') & (d.my_adu == 'No')) | ((d.adu == 'No') & (d.my_adu == 'Yes'))]
    if len(wrong):
        print('\nPermits the rules got wrong (their wording shows what to fix):')
        for _, r in wrong.iterrows():
            text = ' | '.join(str(r[c]) for c in ('PROJECTNAME', 'DESCRIPTION', 'TYPE', 'SUBTYPE') if str(r[c]).strip())
            print(f'  #{r.check_id} rules={r.adu} you={r.my_adu}: {text[:150]}' + (f'  [note: {r.notes}]' if r.notes else ''))

    d[['BUILDINGPERMITID', 'group', 'my_adu', 'my_detached', 'notes']].to_csv('results/2000/corrections.csv', index=False)
    print('\nSaved your labels to results/2000/corrections.csv')
