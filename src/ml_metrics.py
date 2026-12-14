import sqlite3
import pandas as pd
from sklearn.dummy import DummyClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.ensemble import RandomForestClassifier
from sklearn.model_selection import StratifiedKFold, cross_validate
from sklearn.metrics import (precision_score, recall_score, f1_score,
                             roc_auc_score, confusion_matrix)

con = sqlite3.connect("data/epl.db")
df = pd.read_sql("SELECT * FROM matches", con)

# Question: before the match, can we tell whether the HOME team will win?
# Features: betting odds turned into probabilities that add up to 1
for c in ["B365H", "B365D", "B365A"]:
    df["p_" + c[-1]] = 1 / df[c]
total = df[["p_H", "p_D", "p_A"]].sum(axis=1)
for c in ["p_H", "p_D", "p_A"]:
    df[c] = df[c] / total
features = ["p_H", "p_D", "p_A"]
df["home_win"] = (df.Result == "H").astype(int)

X, y = df[features], df["home_win"]
print(f"Home wins: {y.mean():.1%} of matches (so 'always say no' is right {1 - y.mean():.1%} of the time)\n")

models = {
    "Baseline (always 'home win')": DummyClassifier(strategy="constant", constant=1),
    "Logistic regression": LogisticRegression(max_iter=1000),
    "Random forest": RandomForestClassifier(n_estimators=200, max_depth=5, random_state=42),
}

# ---------- Part 1: 5-fold cross-validation ----------
print("=== 5-FOLD CROSS-VALIDATION (mean +/- spread over 5 folds) ===")
cv = StratifiedKFold(n_splits=5, shuffle=True, random_state=42)
scoring = ["accuracy", "precision", "recall", "f1", "roc_auc"]
for name, model in models.items():
    s = cross_validate(model, X, y, cv=cv, scoring=scoring)
    parts = [f"{m}={s['test_' + m].mean():.3f}+/-{s['test_' + m].std():.3f}" for m in scoring]
    print(f"{name}\n  " + "  ".join(parts))

# ---------- Part 2: the honest test - learn from the past, test on the last season ----------
print("\n=== TIME-BASED TEST: train on 2018-2022, test on 2022-2023 ===")
train, test = df[df.Season != "2022-2023"], df[df.Season == "2022-2023"]
lr = LogisticRegression(max_iter=1000).fit(train[features], train.home_win)
proba = lr.predict_proba(test[features])[:, 1]
print(f"ROC-AUC = {roc_auc_score(test.home_win, proba):.3f}  (0.5 = guessing, 1.0 = perfect)")

print("\nThreshold  Precision  Recall   F1     (what happens when we change how sure we must be)")
for t in [0.3, 0.4, 0.5, 0.6]:
    pred = (proba >= t).astype(int)
    print(f"  {t:.1f}       {precision_score(test.home_win, pred):.3f}     {recall_score(test.home_win, pred):.3f}   {f1_score(test.home_win, pred):.3f}")

pred = (proba >= 0.5).astype(int)
tn, fp, fn, tp = confusion_matrix(test.home_win, pred).ravel()
print(f"\nAt 0.5: caught {tp} home wins, missed {fn}, wrongly predicted {fp} home wins, correctly said 'not a home win' {tn} times")