from flask import Flask, jsonify
from flask_cors import CORS

app = Flask(__name__)
CORS(app)

@app.route('/api/hello', methods=['GET'])
def hello():
    return jsonify({"message": "Hello from Python backend!"})

@app.route('/api/predict', methods=['POST'])
def predict():
    return jsonify({
        "prediction": "Model integration in progress",
        "risk_label": "Placeholder"
    })

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=8081)
