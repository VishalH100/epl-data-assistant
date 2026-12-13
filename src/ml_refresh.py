import sqlite3
import pandas as pd
from sklearn.linear_model import LinearRegression
from sklearn.tree import DecisionTreeRegressor, DecisionTreeClassifier
from sklearn.ensemble import RandomForestClassifier
from sklearn.model_selection import train_test_split
from sklearn.metrics import (mean_absolute_error, r2_score, accuracy_score,
                             classification_report, confusion_matrix)

con = sqlite3.connect("data/epl.db")
df = pd.read_sql("SELECT * FROM matches", con)

# ---------- Part 1: regression (explain goals from chances) ----------
print("=== PART 1: Regression - how well do expected goals explain real goals? ===")
X = df[["Home_xG"]]
y = df["Home_Goals"]
X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=42)

lin = LinearRegression().fit(X_train, y_train)
pred = lin.predict(X_test)
print(f"Linear regression: R2 = {r2_score(y_test, pred):.3f}, MAE = {mean_absolute_error(y_test, pred):.3f} goals")
print(f"  Each extra 1.0 of home xG adds about {lin.coef_[0]:.2f} home goals (intercept {lin.intercept_:.2f})")

tree = DecisionTreeRegressor(max_depth=3, random_state=42).fit(X_train, y_train)
pred_t = tree.predict(X_test)
print(f"Decision tree (depth 3): R2 = {r2_score(y_test, pred_t):.3f}, MAE = {mean_absolute_error(y_test, pred_t):.3f} goals")

# ---------- Part 2: classification (predict the result from pre-match odds) ----------
print("\n=== PART 2: Classification - predict H/D/A from pre-match betting odds ===")
# Turn odds into probabilities that add up to 1
for c in ["B365H", "B365D", "B365A"]:
    df["p_" + c[-1]] = 1 / df[c]
total = df[["p_H", "p_D", "p_A"]].sum(axis=1)
for c in ["p_H", "p_D", "p_A"]:
    df[c] = df[c] / total
features = ["p_H", "p_D", "p_A"]

# Split by time: learn from the first four seasons, test on the last one
train = df[df.Season != "2022-2023"]
test = df[df.Season == "2022-2023"]
Xtr, ytr, Xte, yte = train[features], train.Result, test[features], test.Result

baseline = ytr.value_counts().idxmax()
print(f"Baseline (always predict '{baseline}'): accuracy = {(yte == baseline).mean():.3f}")

models = {
    "Decision tree (depth 4)": DecisionTreeClassifier(max_depth=4, random_state=42),
    "Random forest": RandomForestClassifier(n_estimators=200, max_depth=5, random_state=42),
}
for name, model in models.items():
    model.fit(Xtr, ytr)
    p = model.predict(Xte)
    print(f"\n{name}: accuracy = {accuracy_score(yte, p):.3f}")
    print(classification_report(yte, p, zero_division=0))
    print("Confusion matrix (rows = actual A/D/H, columns = predicted A/D/H):")
    print(confusion_matrix(yte, p, labels=["A", "D", "H"]))

rf = models["Random forest"]
print("\nFeature importance (random forest):")
for f, imp in zip(features, rf.feature_importances_):
    print(f"  {f}: {imp:.2f}")