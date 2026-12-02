from flask import Flask, jsonify
from flask_cors import CORS
import random

app = Flask(__name__)
CORS(app)

@app.route('/api/hello', methods=['GET'])
def hello():
    return jsonify({"message": "Hello from Python backend!"})

@app.route('/api/predict', methods=['POST'])
def predict():
    return jsonify({
    "delay_probability": random.randint(1,100) / 100
    })
            
if __name__ == '__main__':
    app.run(host='0.0.0.0', port=8081)
