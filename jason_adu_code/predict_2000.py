"""
Label the year-2000 Northern California permits with the existing rules and model (no retraining),
and make the 120-permit spot-check sheet.

    python3 predict_2000.py data/2000

data/2000 holds the 12 monthly files from the Drive zip (2000-01--data_....csv.gz ... 2000-12--...).
Run train_model.py first: it trains on the September 2026 labels only, and its models are used as-is.

What it does:
  1. Loads all 12 months and gives each permit a county (see counties.py), then keeps Xi's 48
     Northern California counties.
  2. Runs the rules and the trained model on every permit.
       adu, detached, new_adu  = the rules' answers (our final answer, as on September)
       confidence              = the model's probability that the permit is ADU-related
       model_adu, model_detached, agree = the model's second opinion and whether it matches
  3. Saves (both git-ignored: they are row-level):
       results/2000/norcal_2000_predictions.csv.gz   every NorCal permit (ID, month, county, city, answers)
       results/2000/norcal_2000_adu_candidates.csv permits either opinion calls ADU, with their text
  4. Makes a blind spot-check of 120 permits (answers hidden), plus a separate key:
       A  80  random permits the rules call ADU          -> how accurate are our ADU calls?
       B  15  model says ADU, rules say no               -> is the model catching ADUs the rules miss?
       C  15  both say no, but older ADU wording          -> granny, in-law, cottage, studio, caretaker...
       D  10  random other permits both call non-ADU     -> baseline: are misses rare elsewhere?
     Label it with:  python3 label_check.py results/2000/check_sheet.csv
     Score it with:  python3 score_2000.py
"""
import glob
import os
import re
import sys
import warnings

import joblib
import numpy as np
import pandas as pd

import adu_model
import adu_rules
import counties

warnings.filterwarnings('ignore')
OUT = 'results/2000'
SHOW = ['BUILDINGPERMITID', 'month', 'county', 'PROPERTYADDRESSCITY', 'PROJECTNAME', 'DESCRIPTION', 'TYPE',
        'SUBTYPE', 'JOBVALUE']
# wording people used for ADUs before "ADU" was common, that the rules don't already count
OLDER_WORDING = re.compile(
    r"granny|in-?\s?law|cottage|\bstudio\b|caretaker|rental unit|living quarters|guest (?:room|unit)|"
    r"accessory (?:unit|apartment|living|residen)|pool ?house|"
    r"(?:second|2nd|additional) (?:residence|house|home|sfd|sfr)|"
    r"(?:apt|apartment|unit|living|quarters)[^|]{0,20}(?:over|above) (?:the )?garage")


def load_months(folder):
    files = sorted(glob.glob(os.path.join(folder, '*.csv*')))
    if not files:
        sys.exit(f'No .csv or .csv.gz files found in {folder}')
    parts = []
    for f in files:
        d = pd.read_csv(f, low_memory=False, dtype={'STATECOUNTYFIPS': str, 'PROPERTYADDRESSZIP': str})
        d['month'] = pd.to_datetime(d['EFFECTIVEDATE'], errors='coerce').dt.strftime('%Y-%m')
        parts.append(d)
        print(f'  {os.path.basename(f)[:7]}: {len(d):,} permits')
    return pd.concat(parts, ignore_index=True)


def take(rows, n, seed, group):
    return rows.sample(min(n, len(rows)), random_state=seed).assign(group=group, group_size=len(rows))


if __name__ == '__main__':
    os.makedirs(OUT, exist_ok=True)
    print('Loading 2000 permits...')
    df = load_months(sys.argv[1])
    df = df[df['month'].str.startswith('2000', na=False)]
    fips, how = counties.assign_county(df)
    df['county_fips'], df['county_source'] = fips, how
    print(f'\nCalifornia 2000: {len(df):,} permits. County from: {how.value_counts().to_dict()}')
    print(f'  Dropped {fips.isna().sum():,} permits with no California county.')
    df = df[df['county_fips'].isin(counties.NORCAL.keys())].reset_index(drop=True)
    df['county'] = df['county_fips'].map(counties.NORCAL)
    df['area'] = df['county_fips'].map(counties.AREA_OF)
    print(f'Northern California (48 counties): {len(df):,} permits in {df["county"].nunique()} counties')

    # ---- two opinions, no retraining
    m1 = joblib.load('models/adu_model.joblib')
    m2 = joblib.load('models/detached_model.joblib')
    rules = adu_rules.classify(df[adu_model.TEXT_COLS])
    X = adu_model.prepare(df)
    df['adu'] = rules['pred_adu'].values
    df['detached'] = rules['pred_detached'].values
    df['new_adu'] = rules['pred_new_adu'].values
    df['reason'] = rules['reason'].values
    prob = m1.predict_proba(X)[:, list(m1.classes_).index('Yes')]
    df['model_adu'] = np.where(prob >= 0.5, 'Yes', 'No')       # decide on the exact probability...
    df['confidence'] = prob.round(3)                           # ...and round only for display
    either = (df['adu'] == 'Yes') | (df['model_adu'] == 'Yes')
    df['model_detached'] = None
    df.loc[either, 'model_detached'] = m2.predict(X[either])
    df['agree'] = np.where(df['adu'] == df['model_adu'], 'agree', 'check')

    n_rule, n_model, n_both = (df.adu == 'Yes').sum(), (df.model_adu == 'Yes').sum(), ((df.adu == 'Yes') & (df.model_adu == 'Yes')).sum()
    print(f'\nRules call {n_rule:,} permits ADU-related ({n_rule / len(df):.2%}); model {n_model:,}; both {n_both:,}.')
    print(f'Of the {either.sum():,} either one calls ADU, they agree on {n_both / either.sum():.0%} '
          f'(September 2026: 94%), so 2000 wording differs a lot from 2026.')
    print('Detached answers for rules-ADU permits:', df.loc[df.adu == 'Yes', 'detached'].value_counts().to_dict())

    # ---- save row-level results (git-ignored)
    base = ['BUILDINGPERMITID', 'PERMITNUMBER', 'month', 'county_fips', 'county', 'area', 'PROPERTYADDRESSCITY',
            'county_source', 'adu', 'detached', 'new_adu', 'confidence', 'model_adu', 'model_detached', 'agree']
    df[base].to_csv(f'{OUT}/norcal_2000_predictions.csv.gz', index=False)
    text = ['PROJECTNAME', 'DESCRIPTION', 'TYPE', 'SUBTYPE', 'JOBVALUE', 'reason']
    df[either][base + text].to_csv(f'{OUT}/norcal_2000_adu_candidates.csv', index=False)
    print(f'\nSaved {len(df):,} rows to {OUT}/norcal_2000_predictions.csv.gz')
    print(f'Saved {either.sum():,} ADU candidates (with text) to {OUT}/norcal_2000_adu_candidates.csv')

    # ---- blind spot-check of 120 (never overwrite a sheet that already has your answers)
    if os.path.exists(f'{OUT}/check_sheet.csv'):
        old = pd.read_csv(f'{OUT}/check_sheet.csv', dtype=str, keep_default_na=False)
        if (old['my_adu'].str.strip() != '').any():
            sys.exit(f'\n{OUT}/check_sheet.csv already has your answers, so it was left as is.')
    clean = lambda c: df[c].map(adu_rules.norm)
    txt = clean('PROJECTNAME') + ' | ' + clean('DESCRIPTION') + ' | ' + clean('TYPE') + ' | ' + clean('SUBTYPE')
    no = (df.adu == 'No')
    older = no & (df.model_adu == 'No') & txt.str.contains(OLDER_WORDING)
    rest = no & (df.model_adu == 'No') & ~older
    key = pd.concat([
        take(df[df.adu == 'Yes'], 80, 1, 'A rules say ADU (random)'),
        take(df[no & (df.model_adu == 'Yes')], 15, 2, 'B model says ADU, rules no'),
        take(df[older], 15, 3, 'C both no, older ADU wording'),
        take(df[rest], 10, 4, 'D both no, random'),
    ]).sample(frac=1, random_state=0).reset_index(drop=True)
    key.insert(0, 'check_id', range(1, len(key) + 1))
    sheet = key[['check_id'] + SHOW].copy()
    sheet['my_adu'], sheet['my_detached'], sheet['notes'] = '', '', ''
    sheet.to_csv(f'{OUT}/check_sheet.csv', index=False)
    key[['check_id', 'BUILDINGPERMITID', 'group', 'group_size', 'county', 'month', 'adu', 'detached',
         'model_adu', 'model_detached', 'confidence']].to_csv(f'{OUT}/check_key.csv', index=False)
    print(f'\nSpot-check: {len(sheet)} permits in {OUT}/check_sheet.csv '
          f'(groups: {key.group.value_counts().sort_index().to_dict()})')
    print('Pool sizes:', key.groupby('group').group_size.first().to_dict())
