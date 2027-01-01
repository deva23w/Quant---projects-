# ML Prediction Engine

A complete **machine learning pipeline** with model training, evaluation, and REST API serving. Implements linear regression and logistic regression from scratch — no external ML libraries.

## What It Does

A production-grade ML system that:
- **Generates synthetic training data** for both regression and classification tasks
- **Trains models** from scratch using normal equations (linear regression) and gradient descent (logistic regression)
- **Evaluates models** with R², MSE, and accuracy metrics
- **Saves models** as JSON files for persistence
- **Serves predictions** via a REST API

## Architecture

```
ml-prediction-engine/
├── models/
│   ├── training/
│   │   ├── model.py       # LinearRegression + LogisticRegression classes
│   │   ├── train.py       # Training pipeline with data generation
│   │   └── evaluate.py    # Evaluation metrics
│   ├── data/
│   │   └── generator.py   # Synthetic data generators
│   ├── inference/
│   │   └── predictor.py   # Inference engine
│   └── saved_models/      # Generated model files (JSON)
├── api/
│   └── server.py          # Flask REST API for predictions
├── dashboard/
└── README.md
```

## Tech Stack
- Python 3.10+ standard library only (no numpy, sklearn, or tensorflow)
- Flask for API serving

## Models

### 1. Linear Regression (House Price Prediction)
- **Algorithm:** Normal equations with Gaussian elimination
- **Training data:** 500 samples, 4 features
- **Features:** square_footage, num_bedrooms, condition_score, distance_to_center
- **Target:** house_price (in thousands)
- **Metrics:** R² score, MSE

### 2. Logistic Regression (Loan Approval Prediction)
- **Algorithm:** Gradient descent with sigmoid activation
- **Training data:** 500 samples, 3 features
- **Features:** age, annual_income, credit_score_history_years
- **Target:** approved (1) / rejected (0)
- **Metrics:** Accuracy, probability output

## Quick Start

### Step 1: Train Models
```bash
cd ml-prediction-engine
python models/training/train.py
```

This generates data, trains both models, evaluates them, and saves to `saved_models/`.

### Step 2: Start API Server
```bash
pip install flask flask-cors
python api/server.py
```

## API Endpoints

| Method | Path | Description |
|--------|------|-------------|
| POST | `/api/predict/regression` | Predict house price (4 features) |
| POST | `/api/predict/classification` | Predict loan approval (3 features) |
| GET | `/api/model/regression` | Get model coefficients |
| GET | `/api/model/classification` | Get model coefficients |
| GET | `/api/model/regression/metrics` | Get R², MSE |
| GET | `/api/model/classification/metrics` | Get accuracy |

## Example: Predict House Price

```bash
curl -X POST http://localhost:5000/api/predict/regression \
  -H "Content-Type: application/json" \
  -d '{"features": [2000, 3, 8.5, 5]}'
```

Response:
```json
{
    "prediction": 287.42,
    "model": "LinearRegression",
    "features": ["square_footage", "num_bedrooms", "condition_score", "distance_to_center"],
    "r_squared": 0.98
}
```

## Example: Predict Loan Approval

```bash
curl -X POST http://localhost:5000/api/predict/classification \
  -H "Content-Type: application/json" \
  -d '{"features": [30, 80000, 5]}'
```

Response:
```json
{
    "prediction": 1,
    "probability": 0.87,
    "label": "Approved",
    "accuracy": 0.95
}
```

## How It Works

### Linear Regression
1. Construct the X'X matrix and X'y vector
2. Solve the linear system using **Gaussian elimination with partial pivoting**
3. Extract coefficients and intercept
4. Compute R² and MSE for evaluation

### Logistic Regression
1. Initialize coefficients to zero
2. For each epoch: forward pass (sigmoid), compute gradients, update weights
3. Sigmoid function with overflow protection
4. Classification threshold at 0.5
5. Accuracy computed after training

## Ideal For
- Demonstrating senior-level ML fundamentals
- Understanding how models work under the hood
- Production ML API serving
- Real-world prediction systems
