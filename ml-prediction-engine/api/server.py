"""
ML Prediction Engine — REST API Server
Serves trained models for regression and classification predictions.

Run: python server.py  →  http://localhost:5000
"""

import os
import json
from flask import Flask, request, jsonify
from flask_cors import CORS
from models.training.model import LinearRegression, LogisticRegression

app = Flask(__name__)
CORS(app)

MODEL_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "saved_models")

# Load models on startup
regression_model = None
classification_model = None

def load_models():
    global regression_model, classification_model
    reg_path = os.path.join(MODEL_DIR, "linear_regression.json")
    cls_path = os.path.join(MODEL_DIR, "logistic_regression.json")

    if os.path.exists(reg_path):
        regression_model = LinearRegression.load(reg_path)
        print(f"  Loaded regression model (R²={regression_model.r_squared})")
    else:
        print("  No regression model found. Run train.py first.")

    if os.path.exists(cls_path):
        classification_model = LogisticRegression.load(cls_path)
        print(f"  Loaded classification model (accuracy={classification_model.accuracy:.2%})")
    else:
        print("  No classification model found. Run train.py first.")

@app.route("/")
def home():
    return jsonify({
        "service": "ML Prediction Engine",
        "version": "1.0.0",
        "models": {
            "regression": regression_model is not None,
            "classification": classification_model is not None
        },
        "endpoints": {
            "POST /api/predict/regression": "House price prediction (4 features)",
            "POST /api/predict/classification": "Loan approval prediction (3 features)",
            "GET /api/model/regression": "Get regression model details",
            "GET /api/model/classification": "Get classification model details",
            "GET /api/model/regression/metrics": "Get regression metrics",
            "GET /api/model/classification/metrics": "Get classification metrics"
        }
    })

@app.route("/api/predict/regression", methods=["POST"])
def predict_regression():
    if not regression_model:
        return jsonify({"error": "Regression model not trained. Run train.py first."}), 503

    data = request.get_json()
    features = data.get("features")
    if not features or len(features) != len(regression_model.feature_names):
        return jsonify({"error": f"Expected {len(regression_model.feature_names)} features: {regression_model.feature_names}"}), 400

    prediction = regression_model.predict([features])[0]
    return jsonify({
        "prediction": round(prediction, 2),
        "model": "LinearRegression",
        "features": regression_model.feature_names,
        "input": features,
        "r_squared": regression_model.r_squared
    })

@app.route("/api/predict/classification", methods=["POST"])
def predict_classification():
    if not classification_model:
        return jsonify({"error": "Classification model not trained. Run train.py first."}), 503

    data = request.get_json()
    features = data.get("features")
    if not features or len(features) != len(classification_model.feature_names):
        return jsonify({"error": f"Expected {len(classification_model.feature_names)} features: {classification_model.feature_names}"}), 400

    pred = classification_model.predict([features])[0]
    prob = classification_model.predict_proba([features])[0]
    return jsonify({
        "prediction": pred,
        "probability": round(prob, 4),
        "label": "Approved" if pred == 1 else "Rejected",
        "model": "LogisticRegression",
        "features": classification_model.feature_names,
        "input": features,
        "accuracy": round(classification_model.accuracy, 4)
    })

@app.route("/api/model/regression")
def regression_details():
    if not regression_model:
        return jsonify({"error": "Model not loaded"}), 404
    return jsonify({
        "model_type": "LinearRegression",
        "feature_names": regression_model.feature_names,
        "coefficients": regression_model.coefficients,
        "intercept": regression_model.intercept
    })

@app.route("/api/model/classification")
def classification_details():
    if not classification_model:
        return jsonify({"error": "Model not loaded"}), 404
    return jsonify({
        "model_type": "LogisticRegression",
        "feature_names": classification_model.feature_names,
        "coefficients": classification_model.coefficients,
        "intercept": classification_model.intercept
    })

@app.route("/api/model/regression/metrics")
def regression_metrics():
    if not regression_model:
        return jsonify({"error": "Model not loaded"}), 404
    return jsonify({
        "r_squared": regression_model.r_squared,
        "mse": regression_model.mse,
        "feature_names": regression_model.feature_names,
        "trained_at": regression_model.save.__self__ if hasattr(regression_model, 'save') else None
    })

@app.route("/api/model/classification/metrics")
def classification_metrics():
    if not classification_model:
        return jsonify({"error": "Model not loaded"}), 404
    return jsonify({
        "accuracy": round(classification_model.accuracy, 4),
        "feature_names": classification_model.feature_names
    })

if __name__ == "__main__":
    print("=" * 60)
    print("ML PREDICTION ENGINE — API Server")
    print("=" * 60)
    load_models()
    print(f"\nAPI running on http://localhost:5000")
    print(f"Docs: http://localhost:5000")
    print("=" * 60)
    app.run(host="0.0.0.0", port=5000, debug=True)
