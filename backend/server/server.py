from datetime import datetime

import joblib
import pandas as pd
from flask import Flask, jsonify, request
from flask_cors import CORS

app = Flask(__name__)
CORS(app)

# Trained by model/lib/train.py
model = joblib.load("models/model.pkl")


# Only about 20% of flights are late, so 30% is already a high risk
# Keep these cutoffs the same as getRiskTier in frontend/public/js/requests.js
def risk_label(probability):
    if probability >= 0.30:
        return "High Risk"
    if probability >= 0.15:
        return "Moderate Risk"
    return "Low Risk"


@app.route('/api/hello', methods=['GET'])
def hello():
    return jsonify({"message": "Hello from Python backend!"})


@app.route('/api/predict', methods=['POST'])
def predict():
    data = request.get_json(silent=True) or {}
    try:
        carrier = data["carrier_code"]
        origin = data["origin_airport"]
        date = datetime.strptime(data["flight_date"], "%Y-%m-%d")
        time = datetime.strptime(data["scheduled_arrival_time"], "%H:%M")
    except (KeyError, TypeError, ValueError):
        return jsonify({"error": "Missing or invalid flight details."}), 400

    if carrier not in ("UA", "WN"):
        return jsonify({"error": "Carrier must be UA or WN."}), 400

    # These must match features in model/lib/train.py
    flight = pd.DataFrame([{
        "carrier": carrier,
        "origin": origin,
        "month": date.month,
        "day_of_week": date.weekday(),
        "arrival_hour": time.hour,
    }]).astype({"carrier": "category", "origin": "category"})

    probability = round(float(model.predict_proba(flight)[0, 1]), 2)
    return jsonify({
        "delay_probability": probability,
        "risk_label": risk_label(probability),
    })


if __name__ == '__main__':
    app.run(host='0.0.0.0', port=8081)
