"""Hybrid symptom-analysis engine.

Layer 1 (rule-based): extract symptoms from free Bangla/English text using
keyword mappings from data/diseases.json, then score every disease by how
well its symptom profile matches.

Layer 2 (ML): a Decision Tree (ml/model.pkl) predicts disease probabilities
from the extracted symptom vector. The two scores are blended for the final
ranking. If the model file is missing it is retrained automatically.
"""
import json
import os
import re
import threading

import joblib
import numpy as np

from . import DATA_DIR
from .train_model import MODEL_PATH, train

MAX_INPUT_LENGTH = 1000

_lock = threading.Lock()
_knowledge = None
_model_bundle = None


def _get_knowledge():
    global _knowledge
    if _knowledge is None:
        with _lock:
            if _knowledge is None:
                with open(os.path.join(DATA_DIR, "diseases.json"),
                          encoding="utf-8") as f:
                    _knowledge = json.load(f)
    return _knowledge


def _get_model():
    global _model_bundle
    if _model_bundle is None:
        with _lock:
            if _model_bundle is None:
                if not os.path.exists(MODEL_PATH):
                    train(verbose=False)  # self-heal: retrain instead of crashing
                _model_bundle = joblib.load(MODEL_PATH)
    return _model_bundle


def _normalize(text):
    text = text.lower()
    # keep Bangla + latin letters/digits, collapse everything else to spaces
    text = re.sub(r"[^\wঀ-৿]+", " ", text, flags=re.UNICODE)
    return " " + re.sub(r"\s+", " ", text).strip() + " "


def extract_symptoms(text):
    """Return the list of symptom ids whose keywords appear in the text."""
    knowledge = _get_knowledge()
    normalized = _normalize(text)
    found = []
    for sym_id, sym in knowledge["symptoms"].items():
        matched = False
        for kw in sym.get("keywords_bn", []):
            if kw in normalized:
                matched = True
                break
        if not matched:
            for kw in sym.get("keywords_en", []):
                # word-boundary match so "gas" doesn't fire inside "gastric"
                if re.search(r"(?<!\w)" + re.escape(kw.lower()) + r"(?!\w)",
                             normalized):
                    matched = True
                    break
        if matched:
            found.append(sym_id)
    return found


def _rule_scores(extracted):
    """Score each disease 0..1 by symptom overlap, weighting key symptoms."""
    knowledge = _get_knowledge()
    extracted_set = set(extracted)
    scores = {}
    for disease in knowledge["diseases"]:
        symptoms = set(disease["symptoms"])
        keys = set(disease.get("key_symptoms") or list(symptoms)[:2])
        matched = symptoms & extracted_set
        if not matched:
            continue
        coverage = len(matched) / len(symptoms)
        key_hit = len(keys & extracted_set) / len(keys)
        precision = len(matched) / len(extracted_set)
        scores[disease["id"]] = 0.35 * coverage + 0.45 * key_hit + 0.20 * precision
    return scores


def _ml_scores(extracted):
    """Decision-tree probability per disease for the extracted symptom vector."""
    try:
        bundle = _get_model()
    except Exception:
        return {}  # ML layer is optional; rules still work
    model = bundle["model"]
    symptom_ids = bundle["symptom_ids"]
    vec = np.zeros((1, len(symptom_ids)), dtype=np.int8)
    for s in extracted:
        if s in symptom_ids:
            vec[0, symptom_ids.index(s)] = 1
    proba = model.predict_proba(vec)[0]
    return dict(zip(model.classes_, proba))


def analyze(text, lang="bn"):
    """Analyze free-text symptoms. Returns a result dict, never raises for bad input."""
    knowledge = _get_knowledge()

    if not text or not text.strip():
        return {"ok": False, "error": "empty",
                "message_bn": "অনুগ্রহ করে আপনার উপসর্গ লিখুন বা বলুন।",
                "message_en": "Please type or speak your symptoms."}

    text = text.strip()[:MAX_INPUT_LENGTH]
    extracted = extract_symptoms(text)

    if not extracted:
        return {"ok": False, "error": "no_match",
                "message_bn": "দুঃখিত, উপসর্গটি বুঝতে পারিনি। আরও বিস্তারিতভাবে লিখুন — যেমন: \"জ্বর, মাথা ব্যথা, কাশি\"।",
                "message_en": "Sorry, I couldn't recognize the symptoms. Please describe in more detail — e.g., \"fever, headache, cough\"."}

    rule = _rule_scores(extracted)
    ml = _ml_scores(extracted)

    combined = {}
    for disease_id in set(rule) | set(ml):
        r = rule.get(disease_id, 0.0)
        m = ml.get(disease_id, 0.0)
        if r == 0:
            continue  # never suggest a disease with zero symptom overlap
        # rule-dominant blend: the ML tree refines the ranking but cannot
        # override a clearly better rule-based match
        combined[disease_id] = 0.8 * r + 0.2 * m

    diseases_by_id = {d["id"]: d for d in knowledge["diseases"]}
    ranked = sorted(combined.items(), key=lambda kv: kv[1], reverse=True)[:3]

    symptom_meta = knowledge["symptoms"]
    red_flag_hits = [s for s in extracted if s in knowledge.get("red_flags", [])]

    results = []
    for disease_id, score in ranked:
        d = diseases_by_id[disease_id]
        matched = [s for s in extracted if s in d["symptoms"]]
        results.append({
            "id": d["id"],
            "name_bn": d["name_bn"],
            "name_en": d["name_en"],
            "severity": d["severity"],
            "confidence": round(min(score, 0.95) * 100),
            "advice_bn": d["advice_bn"],
            "advice_en": d["advice_en"],
            "matched_symptoms": [
                {"id": s, "bn": symptom_meta[s]["bn"], "en": symptom_meta[s]["en"]}
                for s in matched
            ],
            "medicines": d.get("medicines", []),
        })

    return {
        "ok": True,
        "input_text": text,
        "extracted_symptoms": [
            {"id": s, "bn": symptom_meta[s]["bn"], "en": symptom_meta[s]["en"]}
            for s in extracted
        ],
        "red_flag": bool(red_flag_hits),
        "red_flag_symptoms": [
            {"id": s, "bn": symptom_meta[s]["bn"], "en": symptom_meta[s]["en"]}
            for s in red_flag_hits
        ],
        "results": results,
    }
