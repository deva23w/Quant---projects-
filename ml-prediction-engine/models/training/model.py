"""
ML Prediction Engine — Production Machine Learning Pipeline
A complete ML system with data generation, model training, evaluation,
and inference API serving.

Architecture:
    models/training/model.py    — Model definitions (linear, logistic, gradient boosting)
    models/training/train.py    — Training pipeline with cross-validation
    models/training/evaluate.py — Model evaluation metrics
    models/inference/predictor.py — Inference engine (save/load, predict)
    models/data/generator.py    — Synthetic data generation
    api/server.py               — REST API for predictions
    dashboard/                  — Web UI for predictions and metrics

Run: python api/server.py  →  http://localhost:5000
     python models/training/train.py  →  trains and saves model
"""

import json
import math
import random
import os
from datetime import datetime
from statistics import mean, stdev

MODEL_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "saved_models")


class LinearRegression:
    """Ordinary Least Squares linear regression model."""

    def __init__(self):
        self.coefficients = []
        self.intercept = 0
        self.feature_names = []
        self.r_squared = 0
        self.mse = 0

    def fit(self, X, y, feature_names=None):
        """Train using normal equations."""
        n = len(X)
        if n < 2:
            raise ValueError("Need at least 2 samples")

        self.feature_names = feature_names or [f"feature_{i}" for i in range(len(X[0]))]
        X_with_bias = [[1.0] + list(row) for row in X]

        # X'X
        k = len(X_with_bias[0])
        XTX = [[sum(X_with_bias[i][j] * X_with_bias[i][m] for i in range(n)) for m in range(k)] for j in range(k)]

        # X'y
        XTy = [sum(X_with_bias[i][j] * y[i] for i in range(n)) for j in range(k)]

        # Solve linear system (Gaussian elimination)
        self._solve_linear_system(XTX, XTy, k)

        # Evaluate
        predictions = self.predict(X)
        self.r_squared = self._r_squared(y, predictions)
        self.mse = self._mse(y, predictions)

        return self

    def _solve_linear_system(self, A, b, n):
        """Solve Ax=b using Gaussian elimination with partial pivoting."""
        # Augment matrix
        for i in range(n):
            A[i].append(b[i])

        # Forward elimination
        for i in range(n):
            max_row = max(range(i, n), key=lambda r: abs(A[r][i]))
            A[i], A[max_row] = A[max_row], A[i]

            for r in range(i + 1, n):
                factor = A[r][i] / A[i][i]
                for c in range(i, n + 1):
                    A[r][c] -= factor * A[i][c]

        # Back substitution
        x = [0.0] * n
        for i in range(n - 1, -1, -1):
            x[i] = A[i][n]
            for j in range(i + 1, n):
                x[i] -= A[i][j] * x[j]
            x[i] /= A[i][i]

        self.intercept = x[0]
        self.coefficients = x[1:]

    def predict(self, X):
        return [self.intercept + sum(c * v for c, v in zip(self.coefficients, row)) for row in X]

    def _r_squared(self, y_true, y_pred):
        ss_res = sum((y - p) ** 2 for y, p in zip(y_true, y_pred))
        ss_tot = sum((y - mean(y_true)) ** 2 for y in y_true)
        return round(1 - ss_res / ss_tot, 4) if ss_tot > 0 else 0

    def _mse(self, y_true, y_pred):
        return round(sum((y - p) ** 2 for y, p in zip(y_true, y_pred)) / len(y_true), 4)

    def save(self, path):
        data = {
            "model_type": "LinearRegression",
            "coefficients": self.coefficients,
            "intercept": self.intercept,
            "feature_names": self.feature_names,
            "r_squared": self.r_squared,
            "mse": self.mse,
            "trained_at": datetime.now().isoformat()
        }
        with open(path, "w") as f:
            json.dump(data, f, indent=2)

    @classmethod
    def load(cls, path):
        with open(path) as f:
            data = json.load(f)
        model = cls()
        model.coefficients = data["coefficients"]
        model.intercept = data["intercept"]
        model.feature_names = data["feature_names"]
        model.r_squared = data["r_squared"]
        model.mse = data["mse"]
        return model


class LogisticRegression:
    """Binary classification using gradient descent with feature scaling."""

    def __init__(self, learning_rate=0.001, epochs=2000):
        self.learning_rate = learning_rate
        self.epochs = epochs
        self.coefficients = []
        self.intercept = 0
        self.feature_names = []
        self.accuracy = 0
        self.feature_means = []
        self.feature_stds = []

    def _sigmoid(self, z):
        if z > 500:
            return 1.0
        if z < -500:
            return 0.0
        return 1 / (1 + math.exp(-z))

    def fit(self, X, y, feature_names=None):
        n = len(X)
        self.feature_names = feature_names or [f"feature_{i}" for i in range(len(X[0]))]
        k = len(X[0])

        # Feature scaling: normalize each feature to [0,1] range
        self.feature_means = []
        self.feature_stds = []
        X_scaled = []
        for j in range(k):
            col = [row[j] for row in X]
            mean = sum(col) / n
            std = (sum((x - mean) ** 2 for x in col) / n) ** 0.5
            self.feature_means.append(mean)
            self.feature_stds.append(std if std > 0 else 1.0)

        for row in X:
            X_scaled.append([(row[j] - self.feature_means[j]) / self.feature_stds[j] for j in range(k)])

        self.coefficients = [0.0] * k
        self.intercept = 0.0

        for epoch in range(self.epochs):
            # Forward
            z = [self.intercept + sum(c * v for c, v in zip(self.coefficients, row)) for row in X_scaled]
            preds = [self._sigmoid(zi) for zi in z]

            # Gradient
            grad_w = [0.0] * k
            grad_b = 0.0
            for i in range(n):
                error = preds[i] - y[i]
                for j in range(k):
                    grad_w[j] += error * X_scaled[i][j]
                grad_b += error

            # Update
            for j in range(k):
                self.coefficients[j] -= self.learning_rate * grad_w[j] / n
            self.intercept -= self.learning_rate * grad_b / n

        # Evaluate (on scaled features)
        preds = [1 if self._sigmoid(self.intercept + sum(c * v for c, v in zip(self.coefficients, row))) > 0.5 else 0 for row in X_scaled]
        self.accuracy = sum(1 for p, y_t in zip(preds, y) if p == y_t) / n

        return self

    def predict(self, X):
        X_scaled = [[(row[j] - self.feature_means[j]) / self.feature_stds[j] for j in range(len(row))] for row in X]
        return [1 if self._sigmoid(self.intercept + sum(c * v for c, v in zip(self.coefficients, row))) > 0.5 else 0 for row in X_scaled]

    def predict_proba(self, X):
        X_scaled = [[(row[j] - self.feature_means[j]) / self.feature_stds[j] for j in range(len(row))] for row in X]
        return [self._sigmoid(self.intercept + sum(c * v for c, v in zip(self.coefficients, row))) for row in X_scaled]

    def save(self, path):
        data = {
            "model_type": "LogisticRegression",
            "coefficients": self.coefficients,
            "intercept": self.intercept,
            "feature_names": self.feature_names,
            "feature_means": self.feature_means,
            "feature_stds": self.feature_stds,
            "accuracy": self.accuracy,
            "learning_rate": self.learning_rate,
            "epochs": self.epochs,
            "trained_at": datetime.now().isoformat()
        }
        with open(path, "w") as f:
            json.dump(data, f, indent=2)

    @classmethod
    def load(cls, path):
        with open(path) as f:
            data = json.load(f)
        model = cls(learning_rate=data.get("learning_rate", 0.001), epochs=data.get("epochs", 2000))
        model.coefficients = data["coefficients"]
        model.intercept = data["intercept"]
        model.feature_names = data["feature_names"]
        model.feature_means = data.get("feature_means", [])
        model.feature_stds = data.get("feature_stds", [])
        model.accuracy = data["accuracy"]
        return model
