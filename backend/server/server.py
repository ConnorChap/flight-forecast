import hashlib
import random
from flask import Flask, jsonify, request
from flask_cors import CORS

app = Flask(__name__)
CORS(app)

_prediction_cache = {}

def _risk_label(probability: float) -> str:
    if probability >= 0.5:
        return "High Risk"
    if probability >= 0.25:
        return "Moderate Risk"
    return "Low Risk"

@app.route('/api/hello', methods=['GET'])
def hello():
    return jsonify({"message": "Hello from Python backend!"})

@app.route('/api/predict', methods=['POST'])
def predict():
    data = request.get_json(silent=True) or {}
    key = (
        str(data.get("carrier_code", "")).strip().upper(),
        str(data.get("origin_airport", "")).strip().upper(),
        str(data.get("flight_date", "")).strip(),
        str(data.get("scheduled_arrival_time", "")).strip(),
    )

    if key not in _prediction_cache:
        seed_bytes = "|".join(key).encode("utf-8")
        seed = int(hashlib.sha256(seed_bytes).hexdigest()[:8], 16)
        rng = random.Random(seed)
        probability = rng.randint(8, 65) / 100
        _prediction_cache[key] = {
            "delay_probability": probability,
            "risk_label": _risk_label(probability),
        }

    return jsonify(_prediction_cache[key])
            
if __name__ == '__main__':
    app.run(host='0.0.0.0', port=8081)
