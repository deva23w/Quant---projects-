"""Synthetic data generators for ML training and testing."""

import random
import math

def generate_regression_data(n_samples=500):
    """
    Generate synthetic data for a house price prediction model.
    Features: [square_footage, num_bedrooms, condition_score, distance_to_center]
    Target: house_price (in thousands)
    """
    random.seed(42)
    X = []
    y = []
    for _ in range(n_samples):
        sqft = random.randint(500, 5000)
        bedrooms = random.randint(1, 6)
        condition = round(random.uniform(0, 10), 1)
        distance = random.randint(1, 50)

        # Price = base + sqft*rate + bedrooms*bonus + condition*bonus - distance*penalty + noise
        price = 50 + (sqft * 0.15) + (bedrooms * 15) + (condition * 8) - (distance * 2)
        price += random.gauss(0, 10)  # noise
        price = max(20, round(price, 2))

        X.append([sqft, bedrooms, condition, distance])
        y.append(price)

    feature_names = ["square_footage", "num_bedrooms", "condition_score", "distance_to_center"]
    return X, y, feature_names

def generate_classification_data(n_samples=500):
    """
    Generate synthetic data for a loan approval prediction model.
    Features: [age, annual_income, credit_score_history_years]
    Target: approved (1) or rejected (0)
    """
    random.seed(42)
    X = []
    y = []
    for _ in range(n_samples):
        age = random.randint(22, 65)
        income = random.randint(20000, 150000)
        credit_years = random.randint(0, 30)

        # Approval logic: higher income, credit history, and age → more likely
        score = (income / 10000) * 0.5 + (credit_years * 2) + (age / 10) * 0.3
        score += random.gauss(0, 5)  # noise
        approved = 1 if score > 25 else 0

        X.append([age, income, credit_years])
        y.append(approved)

    feature_names = ["age", "annual_income", "credit_score_history_years"]
    return X, y, feature_names
