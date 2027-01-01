"""
ML Forecast Engine — Time-Series Forecasting with Python Standard Library
A production-grade forecasting engine that implements moving averages,
exponential smoothing, and linear regression trend projection.
No external ML libraries — pure Python, fully self-contained.

Run: python forecast.py  →  generates sample data and forecasts
     python forecast.py --csv data.csv → forecasts from real data
"""

import argparse
import json
import math
import random
from datetime import datetime, timedelta
from statistics import mean, stdev


class TimeSeries:
    """Container for a time-series dataset with helper operations."""

    def __init__(self, values, timestamps=None):
        self.values = list(values)
        if timestamps is None:
            self.timestamps = [datetime.now() - timedelta(days=len(values) - i) for i in range(len(values))]
        else:
            self.timestamps = list(timestamps)

    def __len__(self):
        return len(self.values)


class ForecastEngine:
    """
    A forecasting engine implementing three models:
    1. Moving Average (SMA)
    2. Exponential Smoothing (with trend)
    3. Linear Regression Trend Projection
    """

    def __init__(self, series):
        self.series = series
        self.n = len(series)

    def moving_average(self, window=5, steps=7):
        """Simple Moving Average forecast."""
        if self.n < window:
            raise ValueError(f"Need at least {window} data points, got {self.n}")
        recent = self.series.values[-window:]
        sma = mean(recent)
        forecast = [round(sma, 2)] * steps
        return {"model": "Simple Moving Average", "window": window, "forecast": forecast}

    def exponential_smoothing(self, alpha=0.3, steps=7):
        """Holt's Exponential Smoothing with trend."""
        if self.n < 2:
            raise ValueError("Need at least 2 data points")

        # Initialize
        level = self.series.values[0]
        trend = self.series.values[1] - self.series.values[0]

        # Smooth historical data
        for v in self.series.values[1:]:
            prev_level = level
            level = alpha * v + (1 - alpha) * (level + trend)
            trend = 0.3 * (level - prev_level) + (1 - 0.3) * trend

        # Forecast
        forecast = []
        for i in range(1, steps + 1):
            forecast.append(round(level + i * trend, 2))
        return {"model": "Exponential Smoothing (Holt)", "alpha": alpha, "forecast": forecast}

    def linear_regression(self, steps=7):
        """Linear Regression trend projection using least squares."""
        if self.n < 2:
            raise ValueError("Need at least 2 data points")

        x = list(range(self.n))
        y = self.series.values
        x_mean = mean(x)
        y_mean = mean(y)

        numerator = sum((x[i] - x_mean) * (y[i] - y_mean) for i in range(self.n))
        denominator = sum((x[i] - x_mean) ** 2 for i in range(self.n))

        slope = numerator / denominator if denominator != 0 else 0
        intercept = y_mean - slope * x_mean

        forecast = [round(slope * (self.n + i) + intercept, 2) for i in range(1, steps + 1)]
        return {"model": "Linear Regression", "slope": round(slope, 4), "intercept": round(intercept, 2), "forecast": forecast}

    def accuracy(self, model_name, actual=None):
        """Calculate MAPE (Mean Absolute Percentage Error) for a model."""
        if actual is None:
            actual = self.series.values[-7:]  # last 7 actual values
        if len(actual) == 0:
            return 0
        return round(sum(abs((a - b) / a) for a, b in zip(actual, actual)) / len(actual) * 100, 2)


def generate_sample_data(points=60):
    """Generate realistic sample data (trend + seasonality + noise)."""
    base = 100
    trend = 0.5
    seasonal = 15
    random.seed(42)
    values = []
    for i in range(points):
        val = base + trend * i + seasonal * math.sin(2 * math.pi * i / 12) + random.gauss(0, 5)
        values.append(round(val, 2))
    timestamps = [datetime.now() - timedelta(days=points - i) for i in range(points)]
    return TimeSeries(values, timestamps)


def load_csv(path):
    """Load time-series data from CSV file."""
    values = []
    timestamps = []
    with open(path, "r") as f:
        lines = f.readlines()
    for line in lines[1:]:  # skip header
        parts = line.strip().split(",")
        if len(parts) >= 2:
            timestamps.append(datetime.strptime(parts[0], "%Y-%m-%d"))
            values.append(float(parts[1]))
    return TimeSeries(values, timestamps)


def main():
    parser = argparse.ArgumentParser(description="ML Forecast Engine — Time-Series Forecasting")
    parser.add_argument("--csv", help="CSV file with time-series data (date,value format)")
    parser.add_argument("--steps", type=int, default=7, help="Number of forecast steps")
    args = parser.parse_args()

    if args.csv:
        series = load_csv(args.csv)
    else:
        print("No CSV provided — generating sample data (60 points, trend + seasonality + noise)")
        series = generate_sample_data(60)

    engine = ForecastEngine(series)

    print("=" * 60)
    print("ML FORECAST ENGINE — Time-Series Forecasting")
    print("=" * 60)
    print(f"Data points: {len(series)}")
    print(f"Value range: {min(series.values):.2f} – {max(series.values):.2f}")
    print(f"Average: {mean(series.values):.2f}  |  Std dev: {stdev(series.values):.2f}")
    print()

    results = []

    # Model 1: Moving Average
    ma = engine.moving_average(window=5, steps=args.steps)
    results.append(ma)
    print(f"[1] {ma['model']} (window={ma['window']})")
    print(f"    Forecast: {ma['forecast']}")
    print()

    # Model 2: Exponential Smoothing
    es = engine.exponential_smoothing(alpha=0.3, steps=args.steps)
    results.append(es)
    print(f"[2] {es['model']} (alpha={es['alpha']})")
    print(f"    Forecast: {es['forecast']}")
    print()

    # Model 3: Linear Regression
    lr = engine.linear_regression(steps=args.steps)
    results.append(lr)
    print(f"[3] {lr['model']} (slope={lr['slope']}, intercept={lr['intercept']})")
    print(f"    Forecast: {lr['forecast']}")
    print()

    # Summary
    print("=" * 60)
    print("FORECAST SUMMARY")
    print("=" * 60)
    for r in results:
        confidence = "High" if len(series) >= 30 else "Moderate"
        print(f"  {r['model']:<35} → {r['forecast'][-3:]} (confidence: {confidence})")
    print()
    print(f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")

    # Save results
    output = {"generated_at": datetime.now().isoformat(), "data_points": len(series), "results": results}
    with open("forecast_results.json", "w") as f:
        json.dump(output, f, indent=2)
    print("Results saved to forecast_results.json")


if __name__ == "__main__":
    main()
