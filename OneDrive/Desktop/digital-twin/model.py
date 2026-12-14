"""Predicts Remaining Useful Life (RUL, hours) from synthetic run-to-failure data."""
import random
import numpy as np
from sklearn.ensemble import RandomForestRegressor
from sklearn.metrics import mean_absolute_error
from sim import Machine

FEATURES = ["temperature", "vibration", "current", "load", "speed", "cooling"]
CAP, WINDOW = 500, 10

def features(window):
    return [sum(r[k] for r in window)/len(window) for k in FEATURES]

def make_data(runs, seed):
    rng, X, y = random.Random(seed), [], []
    for i in range(runs):
        m = Machine("t", "train", rng.uniform(40, 100), rng.uniform(60, 130),
                    rng.uniform(30, 100), seed=seed+i)
        rows = []
        while not m.failed and len(rows) < 3000:
            rows.append(m.step())
        for t in range(WINDOW, len(rows), 5):
            X.append(features(rows[t-WINDOW:t]))
            y.append(min(CAP, len(rows)-t))
    return np.array(X), np.array(y)

def train():
    model = RandomForestRegressor(n_estimators=60, min_samples_leaf=4, random_state=1)
    model.fit(*make_data(250, 1))
    X, y = make_data(50, 9000)  # unseen machines
    mae = mean_absolute_error(y, model.predict(X))
    return model, round(float(mae), 1)

def predict(model, window):
    x = np.array([features(window)])
    trees = np.array([t.predict(x)[0] for t in model.estimators_])
    return float(trees.mean()), float((trees < 48).mean())
