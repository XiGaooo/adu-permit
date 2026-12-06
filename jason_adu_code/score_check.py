"""
Score your hand check of August against the rules and the model.

    python3 score_check.py

Reads results/aug_check_sheet.csv (your answers in my_adu / my_detached)
and results/aug_check_key.csv (what the rules and model said).
Answers can be Yes / No / Not sure (or Y / N / ?). Blank rows are skipped.
"""
import pandas as pd

FIX = {'y': 'Yes', 'yes': 'Yes', 'n': 'No', 'no': 'No', '?': 'Unsure', 'not sure': 'Unsure',
       'unsure': 'Unsure', 'notsure': 'Unsure'}


def tidy(s):
    return s.fillna('').astype(str).str.strip().str.lower().map(lambda v: FIX.get(v, v.title() if v else ''))


if __name__ == '__main__':
    sheet = pd.read_csv('results/aug_check_sheet.csv')
    key = pd.read_csv('results/aug_check_key.csv')
    d = key.merge(sheet[['check_id', 'my_adu', 'my_detached', 'notes']], on='check_id')
    d['my_adu'], d['my_detached'] = tidy(d['my_adu']), tidy(d['my_detached'])
    d = d[d['my_adu'] != '']
    print(f'{len(d)} permits checked by hand\n')

    for group, g in d.groupby('group'):
        size = int(g['group_size_in_august'].iloc[0])
        print(f'{group}  ({len(g)} checked, {size:,} like this in August)')
        print(f'   ADU:      rules right {(g.pred_adu == g.my_adu).sum()}/{len(g)}, '
              f'model right {(g.model_adu == g.my_adu).sum()}/{len(g)}')
        a = g[(g.my_adu == 'Yes') & g.pred_detached.notna()]
        if len(a):
            print(f'   Detached: rules right {(a.pred_detached == a.my_detached).sum()}/{len(a)}, '
                  f'model right {(a.model_detached == a.my_detached).sum()}/{len(a)}')
        print()

    wrong = d[(d.pred_adu != d.my_adu) | (d.pred_adu.eq('Yes') & d.my_adu.eq('Yes') & (d.pred_detached != d.my_detached))]
    if len(wrong):
        print('Permits where the rules disagree with you (look at these for new rule fixes):')
        print(wrong[['check_id', 'group', 'pred_adu', 'my_adu', 'pred_detached', 'my_detached', 'notes']].to_string(index=False))
