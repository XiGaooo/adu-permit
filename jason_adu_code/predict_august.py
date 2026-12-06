"""
Label the August permits and set up the hand check.

    python3 predict_august.py data/2026-08--data_01c76e6c-020b-c4f8-0042-fa070a7c74a6_668_7_0.csv

Run train_model.py first (it saves the models this script uses).

What it does:
  1. Runs the rules AND the trained models on every August permit (two independent opinions).
  2. Final answer = the rules' answer (they scored best on September).
     Confidence  = "agree" when the model says the same thing, "check" when it doesn't.
  3. Prints sanity checks: ADU rate vs September, and how often rules and model agree
     (on September they agreed on 99.8% of permits; a big drop would mean August is different).
  4. Saves results/aug_predictions.csv (every permit either opinion calls an ADU).
  5. Makes a blind hand-check sheet of 60 permits, with no answers shown, plus a separate answer key:
       A  20  both say ADU                  -> are confident ADU calls right?
       B  20  rules and model disagree      -> who is right on the hard cases?
       C  10  both say not ADU, but close   -> are we missing ADUs?
       D  10  both say ADU, disagree on detached -> is the detached call right?
     Fill in results/aug_check_sheet.csv, then run score_check.py.
"""
import os
import sys
import warnings

import joblib
import numpy as np
import pandas as pd

import adu_model
import adu_rules

warnings.filterwarnings('ignore')
SEPT_ADU_RATE, SEPT_AGREE = 0.042, 0.998
SHOW = ['BUILDINGPERMITID', 'COUNTYNAME', 'PROJECTNAME', 'DESCRIPTION', 'TYPE', 'SUBTYPE', 'JOBVALUE']


def take(rows, n, seed):
    return rows.sample(min(n, len(rows)), random_state=seed)


if __name__ == '__main__':
    df = pd.read_csv(sys.argv[1], low_memory=False)
    m1 = joblib.load('models/adu_model.joblib')
    m2 = joblib.load('models/detached_model.joblib')

    # 1. two opinions
    out = adu_rules.classify(df)
    X = adu_model.prepare(df)
    prob = m1.predict_proba(X)[:, list(m1.classes_).index('Yes')]
    out['model_adu'] = np.where(prob >= 0.5, 'Yes', 'No')     # decide on the exact probability
    out['model_adu_prob'] = prob.round(3)                     # round only for display
    either = (out['pred_adu'] == 'Yes') | (out['model_adu'] == 'Yes')
    out['model_detached'] = None
    out.loc[either, 'model_detached'] = m2.predict(X[either])

    # 2. final answer + confidence
    out['adu_check'] = np.where(out['pred_adu'] == out['model_adu'], 'agree', 'check')
    both_adu = (out['pred_adu'] == 'Yes') & (out['model_adu'] == 'Yes')
    out['detached_check'] = None
    out.loc[both_adu, 'detached_check'] = np.where(
        out.loc[both_adu, 'pred_detached'] == out.loc[both_adu, 'model_detached'], 'agree', 'check')

    # 3. sanity checks
    n = len(out)
    rate = (out['pred_adu'] == 'Yes').mean()
    agree = (out['adu_check'] == 'agree').mean()
    det_agree = (out.loc[both_adu, 'detached_check'] == 'agree').mean()
    print(f'August: {n:,} permits')
    print(f'  Rules call {(out.pred_adu == "Yes").sum():,} ADUs ({rate:.1%}); model calls '
          f'{(out.model_adu == "Yes").sum():,} ({(out.model_adu == "Yes").mean():.1%}).  September was {SEPT_ADU_RATE:.1%}.')
    print(f'  Rules and model agree on ADU for {agree:.1%} of permits (September: {SEPT_AGREE:.1%}); '
          f'{(out.adu_check == "check").sum():,} need a check.')
    print(f'  Both say ADU: {both_adu.sum():,}. Of those, detached answers agree {det_agree:.1%} '
          f'(September: 88%).')
    print('  Detached answers (rules) for those ADUs:',
          out.loc[both_adu, 'pred_detached'].value_counts().to_dict())
    print(f'  Both say detached: {((both_adu) & (out.pred_detached == "Yes") & (out.model_detached == "Yes")).sum():,}')

    # 4. save predictions
    keep = SHOW + ['pred_adu', 'model_adu', 'model_adu_prob', 'adu_check',
                   'pred_detached', 'model_detached', 'detached_check', 'pred_new_adu', 'reason']
    out[either][keep].to_csv('results/aug_predictions.csv', index=False)
    print(f'\nSaved {either.sum():,} rows to results/aug_predictions.csv')

    # 5. blind hand-check sheet (never overwrite a sheet that already has your answers)
    if os.path.exists('results/aug_check_sheet.csv'):
        old = pd.read_csv('results/aug_check_sheet.csv', dtype=str, keep_default_na=False)
        if (old['my_adu'].str.strip() != '').any():
            sys.exit('results/aug_check_sheet.csv already has your answers, so it was left as is.')
    close_no =out[(out.pred_adu == 'No') & (out.model_adu == 'No') & (out.model_adu_prob >= 0.05)]
    groups = {
        'A both say ADU': take(out[both_adu], 20, 1),
        'B disagree on ADU': take(out[out.adu_check == 'check'], 20, 2),
        'C both say no, but close': take(close_no.nlargest(200, 'model_adu_prob'), 10, 3),
        'D disagree on detached': take(out[out.detached_check == 'check'], 10, 4),
    }
    key = pd.concat([g.assign(group=name, group_size_in_august=len(pool))
                     for (name, g), pool in zip(groups.items(),
                     [out[both_adu], out[out.adu_check == 'check'], close_no, out[out.detached_check == 'check']])])
    key = key.sample(frac=1, random_state=0).reset_index(drop=True)
    key.insert(0, 'check_id', range(1, len(key) + 1))
    sheet = key[['check_id'] + SHOW].copy()
    sheet['my_adu'] = ''
    sheet['my_detached'] = ''
    sheet['notes'] = ''
    sheet.to_csv('results/aug_check_sheet.csv', index=False)
    key[['check_id', 'BUILDINGPERMITID', 'group', 'group_size_in_august', 'pred_adu', 'model_adu',
         'pred_detached', 'model_detached']].to_csv('results/aug_check_key.csv', index=False)
    print(f'Saved a {len(sheet)}-permit blind check sheet to results/aug_check_sheet.csv '
          '(answers are in results/aug_check_key.csv; don\'t open it until you\'re done)')
