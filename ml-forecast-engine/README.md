# ML Forecast Engine

A production-grade time-series forecasting engine implementing three statistical models.
Pure Python — no external ML libraries required.

## Features
- **Three Forecasting Models**
  - Simple Moving Average (SMA) — smooths short-term fluctuations
  - Holt's Exponential Smoothing — captures trend components
  - Linear Regression — projects trend direction with least squares
- **Sample Data Generator** — Built-in realistic data (trend + seasonality + noise)
- **CSV Input** — Load real time-series data from CSV files
- **JSON Output** — Results saved as structured JSON for integration
- **Zero Dependencies** — Pure Python standard library (statistics, math, json, datetime)

## Stack
Python standard library only

## Quick Start
```bash
# Generate sample data and forecast
python forecast.py

# Forecast from your own CSV (date,value format)
python forecast.py --csv my_data.csv --steps 14
```

## CSV Format
```csv
date,value
2026-01-01,102.5
2026-01-02,105.3
...
```

## Models Explained
| Model | Best For | Method |
|-------|----------|--------|
| Moving Average | Stable, low-variance series | Average of last N points |
| Exponential Smoothing | Series with trend | Level + trend decomposition |
| Linear Regression | Strong linear trends | Least squares projection |

## Ideal For
- Financial time-series forecasting
- Demand planning
- Resource allocation
- Senior-level ML fundamentals demonstration
