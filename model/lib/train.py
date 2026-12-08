"""
Train a model that predicts the chance a flight arrives at DEN 15+ minutes late.
Run from the repo root:  python model/lib/train.py
"""

import joblib
import pandas as pd
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.metrics import roc_auc_score

FEATURES = ["carrier", "origin", "month", "day_of_week", "arrival_hour"]

# Load the flights, skip Spirit (bc it shut down in 2026), and flights with no tail
# number (they never flew, but the data lists them as 0 minutes late)
flights = pd.read_csv("model/data/clean/den-arrivals-cleaned.csv")
flights = flights[flights["Carrier Code"] != "NK"]
flights = flights.dropna(subset=["Tail Number"])

# Build the features
dates = pd.to_datetime(flights["Date (MM/DD/YYYY)"], format="%m/%d/%Y")
flights["carrier"] = flights["Carrier Code"].astype("category")
flights["origin"] = flights["Origin Airport"].astype("category")
flights["month"] = dates.dt.month
flights["day_of_week"] = dates.dt.dayofweek  # Monday = 0
flights["arrival_hour"] = flights["Scheduled Arrival Time"].str[:2].astype(int)
flights["late"] = flights["Arrival Delay (Minutes)"] >= 15

# Train on 2022-2024 and test on 2025, so we're always predicting the future
train = flights[dates.dt.year <= 2024]
test = flights[dates.dt.year == 2025]

# Small trees and few of them; bigger models did worse on 2024
model = HistGradientBoostingClassifier(max_leaf_nodes=8, max_iter=50, random_state=0)
model.fit(train[FEATURES], train["late"])

# Area under curve: 0.5 is a coin flip, 1.0 is perfect
chance_late = model.predict_proba(test[FEATURES])[:, 1]
print(f"AUC on 2025: {roc_auc_score(test['late'], chance_late):.3f}")
print(f"Average predicted: {chance_late.mean():.1%}, actually late: {test['late'].mean():.1%}")

# Retrain on all four years and save it for the server
model.fit(flights[FEATURES], flights["late"])
joblib.dump(model, "backend/models/model.pkl")
print("Saved backend/models/model.pkl")
