"""
Machine-learning model for ADU permits, trained on the hand-labeled September permits.

Two models, one after the other:
  Model 1 - ADU?       Yes / No            (every permit)
  Model 2 - Detached?  Yes / No / Unsure   (only permits that involve an ADU)
new_adu is not modeled: only 460 September permits have that label, so the rules answer it for now.

How a permit becomes numbers the model can use ("features"):
  - Text: PROJECTNAME + DESCRIPTION, and TYPE + SUBTYPE, cleaned the same way as the rules
    (lowercase, A.D.U. -> adu). Turned into word and word-pair scores (TF-IDF), plus 3-5 letter
    pieces of words so typos like "acessory" still look like "accessory".
  - JOBVALUE: put into price ranges (ADUs usually cost $50k-$300k; most other permits are small jobs).

The model is logistic regression: it learns a weight for every word and price range, adds them up,
and turns the total into a probability. It is fast, works well on short text, and its weights can
be read to see which words it relies on.

Only 4.2% of permits are ADUs, so the model is told to weigh the rare ADU permits more heavily
(class_weight="balanced"), and it is judged with precision / recall / F1, not accuracy.

Tried and dropped (see train_model.py notes):
  - STATUS column: made no difference (it is a paperwork stage, not what is being built).
  - Giving the model the rules' answers as extra inputs: the model just copied the rules.
"""
import hashlib
import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder

from adu_rules import norm

TEXT_COLS = ['PROJECTNAME', 'DESCRIPTION', 'TYPE', 'SUBTYPE']
JOB_BINS = [-np.inf, 0, 5_000, 25_000, 75_000, 200_000, 500_000, np.inf]
JOB_NAMES = ['none', 'under 5k', '5-25k', '25-75k', '75-200k', '200-500k', '500k+']


def prepare(df):
    """Step 1: turn raw permit columns into model inputs."""
    X = pd.DataFrame(index=df.index)
    X['main_text'] = df['PROJECTNAME'].map(norm) + ' | ' + df['DESCRIPTION'].map(norm)
    X['type_text'] = df['TYPE'].map(norm) + ' | ' + df['SUBTYPE'].map(norm)
    jv = pd.to_numeric(df['JOBVALUE'], errors='coerce')
    X['job_range'] = pd.cut(jv.fillna(0), JOB_BINS, labels=JOB_NAMES).astype(str)
    X.loc[jv.isna(), 'job_range'] = 'missing'
    return X


def build_model(task):
    """Step 2: the model. task = 'adu' (Yes/No) or 'detached' (Yes/No/Unsure)."""
    features = ColumnTransformer([
        ('words', TfidfVectorizer(ngram_range=(1, 2), min_df=2, sublinear_tf=True), 'main_text'),
        ('letters', TfidfVectorizer(analyzer='char_wb', ngram_range=(3, 5), min_df=3,
                                    sublinear_tf=True, max_features=150_000), 'main_text'),
        ('type_words', TfidfVectorizer(ngram_range=(1, 2), min_df=2, sublinear_tf=True), 'type_text'),
        ('job', OneHotEncoder(handle_unknown='ignore'), ['job_range']),
    ])
    model = LogisticRegression(C=10.0, class_weight='balanced', max_iter=3000)
    return Pipeline([('features', features), ('model', model)])


def address_key(df):
    return df['PROPERTYADDRESSFULL'].fillna(df['BUILDINGPERMITID'].astype(str)).astype(str)


def split_half(df):
    """Same train/test split as the rules: half the addresses train, half test.
    Every permit at one address stays on the same side, so near-copies (a project's
    building, electrical and plumbing permits) can't leak from training into testing."""
    is_train = address_key(df).map(lambda s: int(hashlib.md5(s.encode()).hexdigest(), 16) % 2 == 0)
    return np.where(is_train, 'train', 'test')
