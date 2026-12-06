"""
Run the ADU rules on a permit CSV.

    python run_rules.py permits.csv results.csv

Writes every permit the rules call an ADU (plus any hand-labeled ADU, if labels exist) with the
rule answers and the reason. If the file has hand labels (adu / detached / new_adu columns), it
also prints how often the rules agree with them.
"""
import sys
import pandas as pd
from adu_rules import classify

KEEP = ['BUILDINGPERMITID', 'PERMITNUMBER', 'COUNTYNAME', 'PROPERTYADDRESSFULL', 'PROPERTYADDRESSCITY',
        'STATUS', 'EFFECTIVEDATE', 'PROJECTNAME', 'DESCRIPTION', 'TYPE', 'SUBTYPE']


def compare(d):
    y, p = d['adu'], d['pred_adu']
    tp = ((y == 'Yes') & (p == 'Yes')).sum()
    fp = ((y == 'No') & (p == 'Yes')).sum()
    fn = ((y == 'Yes') & (p == 'No')).sum()
    print(f'Permits: {len(d):,}   hand-labeled ADU: {(y == "Yes").sum():,}')
    print(f'ADU:      {tp:,} found, {fn} missed, {fp} false alarms  '
          f'(precision {tp / (tp + fp):.1%}, recall {tp / (tp + fn):.1%})')
    b = d[(y == 'Yes') & (p == 'Yes')]
    print(f'Detached: {(b.detached == b.pred_detached).mean():.1%} agree')
    print(pd.crosstab(b.detached, b.pred_detached, rownames=['hand'], colnames=['rules']), '\n')
    n = b[b.new_adu.notna()]
    if len(n):
        print(f'New ADU:  {(n.new_adu == n.pred_new_adu).mean():.1%} agree on {len(n)} labeled')


if __name__ == '__main__':
    src, dst = sys.argv[1], sys.argv[2]
    df = pd.read_csv(src, low_memory=False)
    d = classify(df)
    labeled = {'adu', 'detached', 'new_adu'} <= set(d.columns)
    if labeled:
        d = d[d['adu'].notna()]
        compare(d)
        d['adu_match'] = d['adu'] == d['pred_adu']
        d['detached_match'] = (d['detached'] == d['pred_detached']).where(d['adu'] == 'Yes')
        rows = d[(d['adu'] == 'Yes') | (d['pred_adu'] == 'Yes')]
        cols = KEEP + ['adu', 'pred_adu', 'adu_match', 'detached', 'pred_detached', 'detached_match',
                       'new_adu', 'pred_new_adu', 'reason']
    else:
        rows = d[d['pred_adu'] == 'Yes']
        cols = KEEP + ['pred_adu', 'pred_detached', 'pred_new_adu', 'reason']
    rows[[c for c in cols if c in rows.columns]].to_csv(dst, index=False)
    print(f'Wrote {len(rows):,} rows to {dst}')
