"""Train the Decision Tree symptom-classifier and save it to ml/model.pkl.

The training set is generated from data/diseases.json: for every disease we
create binary symptom vectors for the full symptom set plus many partial
subsets (a patient rarely reports every symptom). Every subset keeps at
least half of the disease's key symptoms so the tree learns which symptoms
are discriminative without requiring the full profile.
"""
import json
import math
import os
import random

import joblib
import numpy as np
from sklearn.tree import DecisionTreeClassifier

from . import DATA_DIR, ML_DIR

MODEL_PATH = os.path.join(ML_DIR, "model.pkl")


def _load_knowledge():
    with open(os.path.join(DATA_DIR, "diseases.json"), encoding="utf-8") as f:
        return json.load(f)


def build_dataset(knowledge, subsets_per_disease=120, seed=42):
    rng = random.Random(seed)
    symptom_ids = sorted(knowledge["symptoms"].keys())
    index = {s: i for i, s in enumerate(symptom_ids)}

    X, y = [], []
    for disease in knowledge["diseases"]:
        all_syms = disease["symptoms"]
        key_syms = disease.get("key_symptoms") or all_syms[:2]
        min_keys = max(1, math.ceil(len(key_syms) / 2))

        samples = {tuple(sorted(all_syms)), tuple(sorted(key_syms))}
        # random partial symptom reports, each keeping enough key symptoms
        # to still plausibly indicate this disease
        attempts = 0
        while len(samples) < subsets_per_disease and attempts < subsets_per_disease * 20:
            attempts += 1
            size = rng.randint(min(2, len(all_syms)), len(all_syms))
            subset = rng.sample(all_syms, size)
            if sum(1 for k in key_syms if k in subset) < min_keys:
                continue
            samples.add(tuple(sorted(subset)))

        for sample in samples:
            vec = np.zeros(len(symptom_ids), dtype=np.int8)
            for s in sample:
                if s in index:
                    vec[index[s]] = 1
            X.append(vec)
            y.append(disease["id"])

    return np.array(X), np.array(y), symptom_ids


def train(verbose=True):
    knowledge = _load_knowledge()
    X, y, symptom_ids = build_dataset(knowledge)

    model = DecisionTreeClassifier(random_state=42, class_weight="balanced")
    model.fit(X, y)

    os.makedirs(ML_DIR, exist_ok=True)
    joblib.dump({"model": model, "symptom_ids": symptom_ids}, MODEL_PATH)

    if verbose:
        acc = model.score(X, y)
        print(f"Trained on {len(X)} samples, {len(symptom_ids)} symptom features, "
              f"{len(set(y))} diseases. Training accuracy: {acc:.2%}")
        print(f"Model saved to {MODEL_PATH}")
    return MODEL_PATH


if __name__ == "__main__":
    train()
