"""
Train the ADU models on September, test them fairly, then save final versions for August.

    python3 train_model.py data/task1_dataset_2026-09_3labels.csv

What it does:
  1. Runs the rules on every September permit.
  2. Splits September in half by address (same split as before): train half / test half.
  3. Trains Model 1 (ADU?) and Model 2 (detached?) on the train half only.
  4. Scores the rules and the models on the test half, using precision / recall / F1
     (accuracy is misleading when only 4.2% of permits are ADUs).
  5. Shows how often the rules and the model agree, and how reliable they are when they do.
  6. Retrains both models on ALL of September and saves them to models/ for predict_august.py.

Takes about 2 minutes.
"""
import os
import sys
import warnings

import joblib
import numpy as np
import pandas as pd
from sklearn.metrics import precision_recall_fscore_support

import adu_model
import adu_rules

warnings.filterwarnings('ignore')


def rule_detached_for_all(df):
    """The rules' detached answer for every row (even ones the rules didn't call an ADU),
    so the rules and the model are graded on exactly the same permits."""
    out = []
    for _, r in df.iterrows():
        proj, desc, typ, sub = (adu_rules.norm(r.get(c)) for c in adu_model.TEXT_COLS)
        clean = lambda t: adu_rules.MENU_RE.sub(' ', t)
        out.append(adu_rules.detached_call(clean(desc), clean(' | '.join((proj, typ, sub))))[0])
    return np.array(out)


def scores(y, pred, positive='Yes'):
    p, r, f, _ = precision_recall_fscore_support(y, pred, labels=[positive], zero_division=0)
    return p[0], r[0], f[0]


def line(name, y, pred, positive='Yes'):
    p, r, f = scores(y, pred, positive)
    wrong_yes = int(((pred == positive) & (y != positive)).sum())
    missed = int(((pred != positive) & (y == positive)).sum())
    print(f'  {name:8s} precision {p:6.1%}   recall {r:6.1%}   F1 {f:.3f}   '
          f'({wrong_yes} wrong "{positive}", {missed} missed)')


def agreement(y, a, b, what):
    same = a == b
    print(f'  Rules and model give the same answer on {same.mean():.1%} of {what} '
          f'({(~same).sum()} disagree).')
    print(f'  When they agree, they are right {(a[same] == y[same]).mean():.2%} of the time.')
    print(f'  When they disagree: rules right {(a[~same] == y[~same]).sum()}, '
          f'model right {(b[~same] == y[~same]).sum()}.')


if __name__ == '__main__':
    df = pd.read_csv(sys.argv[1], low_memory=False)
    df = df[df['adu'].notna()].reset_index(drop=True)
    print(f'September: {len(df):,} permits, {(df.adu == "Yes").mean():.1%} are ADUs\n')

    rules = adu_rules.classify(df[adu_model.TEXT_COLS])
    X = adu_model.prepare(df)
    split = adu_model.split_half(df)
    train, test = split == 'train', split == 'test'

    # ------------------------------------------------ Model 1: ADU?
    y = df['adu'].values
    m1 = adu_model.build_model('adu').fit(X[train], y[train])
    model_adu = m1.predict(X[test])
    rule_adu = rules['pred_adu'].values[test]
    print(f'1) ADU?  Test half: {test.sum():,} permits, {(y[test] == "Yes").sum():,} hand-labeled ADUs')
    print(f'  (Saying "No" to everything would be {np.mean(y[test] == "No"):.1%} accurate and find zero ADUs,')
    print('   which is why we use precision and recall instead of accuracy.)')
    line('Rules', y[test], rule_adu)
    line('Model', y[test], model_adu)
    agreement(y[test], rule_adu, model_adu, 'test permits')

    # ------------------------------------------------ Model 2: detached? (hand-labeled ADUs only)
    is_adu = (df['adu'] == 'Yes').values & df['detached'].notna().values
    yd = df['detached'].values
    m2 = adu_model.build_model('detached').fit(X[train & is_adu], yd[train & is_adu])
    t = test & is_adu
    model_det = m2.predict(X[t])
    rule_det = rule_detached_for_all(df[t])
    print(f'\n2) Detached?  Test half: {t.sum():,} hand-labeled ADUs')
    print(f'  Overall agreement with hand labels: rules {(rule_det == yd[t]).mean():.1%}, '
          f'model {(model_det == yd[t]).mean():.1%}')
    line('Rules', yd[t], rule_det)
    line('Model', yd[t], model_det)
    agreement(yd[t], rule_det, model_det, 'test ADUs')
    both = (rule_det == 'Yes') & (model_det == 'Yes')
    print(f'  When BOTH say detached ({both.sum()} permits), the hand label agrees {(yd[t][both] == "Yes").mean():.1%} of the time.')
    print('  Note: the rules\' detached fix came from test-half mistakes, so the rules\' detached score')
    print('  here is a little optimistic. The clean score before the fix was about 90% agreement.')

    # ------------------------------------------------ final models on all of September
    os.makedirs('models', exist_ok=True)
    joblib.dump(adu_model.build_model('adu').fit(X, y), 'models/adu_model.joblib')
    joblib.dump(adu_model.build_model('detached').fit(X[is_adu], yd[is_adu]), 'models/detached_model.joblib')
    print('\nSaved final models (trained on all of September) to models/')
