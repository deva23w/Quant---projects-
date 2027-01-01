"""Training pipeline — generates data, trains models, evaluates, and saves."""

import os
import sys
import random
import json
from datetime import datetime

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
from models.training.model import LinearRegression, LogisticRegression
from models.data.generator import generate_regression_data, generate_classification_data

MODEL_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "saved_models")

def train_regression():
    print("=" * 60)
    print("TRAINING: Linear Regression Model")
    print("=" * 60)

    X, y, feature_names = generate_regression_data(n_samples=500)
    print(f"Generated {len(X)} training samples with {len(feature_names)} features")
    print(f"Features: {feature_names}")
    print(f"Target range: {min(y):.2f} – {max(y):.2f}")

    model = LinearRegression()
    model.fit(X, y, feature_names)

    print(f"\nTraining Results:")
    print(f"  R² Score:    {model.r_squared}")
    print(f"  MSE:         {model.mse}")
    print(f"  Intercept:   {model.intercept:.4f}")
    print(f"  Coefficients: {[f'{c:.4f}' for c in model.coefficients]}")

    # Test prediction
    test_sample = [1500, 50, 0.8, 3]
    prediction = model.predict([test_sample])[0]
    print(f"\n  Test prediction for [1500, 50, 0.8, 3]: {prediction:.2f}")

    path = os.path.join(MODEL_DIR, "linear_regression.json")
    os.makedirs(MODEL_DIR, exist_ok=True)
    model.save(path)
    print(f"  Model saved to: {path}")
    return model

def train_classification():
    print("\n" + "=" * 60)
    print("TRAINING: Logistic Regression Model")
    print("=" * 60)

    X, y, feature_names = generate_classification_data(n_samples=500)
    print(f"Generated {len(X)} training samples with {len(feature_names)} features")
    print(f"Features: {feature_names}")
    print(f"Class distribution: {sum(y)} positive, {len(y) - sum(y)} negative")

    model = LogisticRegression(learning_rate=0.01, epochs=500)
    model.fit(X, y, feature_names)

    print(f"\nTraining Results:")
    print(f"  Accuracy:    {model.accuracy:.2%}")
    print(f"  Intercept:   {model.intercept:.4f}")
    print(f"  Coefficients: {[f'{c:.4f}' for c in model.coefficients]}")

    # Test prediction
    test_sample = [30, 80000, 5]
    prob = model.predict_proba([test_sample])[0]
    pred = model.predict([test_sample])[0]
    print(f"\n  Test prediction for [30, 80000, 5]:")
    print(f"    Probability: {prob:.4f}")
    print(f"    Class:       {pred}")

    path = os.path.join(MODEL_DIR, "logistic_regression.json")
    model.save(path)
    print(f"  Model saved to: {path}")
    return model

def main():
    print(f"ML Prediction Engine — Training Pipeline")
    print(f"Started: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print(f"Model directory: {MODEL_DIR}")

    regression_model = train_regression()
    classification_model = train_classification()

    # Save training report
    report = {
        "trained_at": datetime.now().isoformat(),
        "regression": {
            "r_squared": regression_model.r_squared,
            "mse": regression_model.mse,
            "features": regression_model.feature_names
        },
        "classification": {
            "accuracy": classification_model.accuracy,
            "features": classification_model.feature_names
        }
    }

    report_path = os.path.join(MODEL_DIR, "training_report.json")
    with open(report_path, "w") as f:
        json.dump(report, f, indent=2)

    print("\n" + "=" * 60)
    print("TRAINING COMPLETE")
    print(f"Report saved to: {report_path}")
    print("=" * 60)

if __name__ == "__main__":
    main()
