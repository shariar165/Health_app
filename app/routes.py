"""All page and JSON API routes."""
import json
import logging

from flask import Blueprint, jsonify, render_template, request

from . import database, symptom_checker

bp = Blueprint("main", __name__)
log = logging.getLogger(__name__)


# ------------------------------------------------------------------ pages

@bp.route("/")
def index():
    return render_template("index.html")


@bp.route("/checker")
def checker():
    return render_template("checker.html")


@bp.route("/medicines")
def medicines():
    q = request.args.get("q", "").strip()
    try:
        meds = database.search_medicines(q)
    except Exception:
        log.exception("medicine search failed")
        meds = []
    return render_template("medicines.html", medicines=meds, query=q)


@bp.route("/doctors")
def doctors():
    district = request.args.get("district", "").strip()
    specialty = request.args.get("specialty", "").strip()
    try:
        docs = database.search_doctors(district, specialty)
        districts, specialties = database.get_doctor_filters()
    except Exception:
        log.exception("doctor search failed")
        docs, districts, specialties = [], [], []
    return render_template("doctors.html", doctors=docs, districts=districts,
                           specialties=specialties, sel_district=district,
                           sel_specialty=specialty)


@bp.route("/history")
def history():
    try:
        entries = database.get_history()
    except Exception:
        log.exception("history load failed")
        entries = []
    return render_template("history.html", entries=entries)


@bp.route("/about")
def about():
    return render_template("about.html")


# ------------------------------------------------------------------ APIs

@bp.route("/api/check", methods=["POST"])
def api_check():
    payload = request.get_json(silent=True) or {}
    text = payload.get("symptoms", "")
    if not isinstance(text, str):
        text = str(text or "")

    try:
        result = symptom_checker.analyze(text)
    except Exception:
        log.exception("symptom analysis failed")
        return jsonify({"ok": False, "error": "internal",
                        "message_bn": "দুঃখিত, একটি সমস্যা হয়েছে। আবার চেষ্টা করুন।",
                        "message_en": "Sorry, something went wrong. Please try again."}), 500

    if result.get("ok"):
        # attach full medicine details from the local database
        try:
            for r in result["results"]:
                r["medicine_details"] = database.get_medicines_by_brands(r["medicines"])
        except Exception:
            log.exception("medicine lookup failed")
            for r in result["results"]:
                r.setdefault("medicine_details", [])

        # record the consultation for the patient-history feature
        try:
            top = result["results"][0] if result["results"] else None
            database.save_history(
                symptoms_text=result["input_text"],
                matched_symptoms=json.dumps(
                    [s["bn"] for s in result["extracted_symptoms"]],
                    ensure_ascii=False),
                result_disease=(f'{top["name_bn"]} ({top["name_en"]})' if top else "—"),
                confidence=(top["confidence"] if top else 0),
                advice=(top["advice_bn"] if top else ""),
                red_flag=result["red_flag"],
            )
        except Exception:
            log.exception("failed to save history")  # analysis still returned

    return jsonify(result)


@bp.route("/api/history/<int:entry_id>", methods=["DELETE"])
def api_delete_history(entry_id):
    try:
        deleted = database.delete_history_entry(entry_id)
    except Exception:
        log.exception("history delete failed")
        return jsonify({"ok": False}), 500
    return jsonify({"ok": deleted}), (200 if deleted else 404)


@bp.route("/api/history/clear", methods=["POST"])
def api_clear_history():
    try:
        database.clear_history()
    except Exception:
        log.exception("history clear failed")
        return jsonify({"ok": False}), 500
    return jsonify({"ok": True})


# ------------------------------------------------------------------ errors

@bp.app_errorhandler(404)
def not_found(e):
    return render_template("error.html", code=404,
                           message_bn="পেজটি খুঁজে পাওয়া যায়নি।",
                           message_en="Page not found."), 404


@bp.app_errorhandler(500)
def server_error(e):
    return render_template("error.html", code=500,
                           message_bn="সার্ভারে একটি সমস্যা হয়েছে।",
                           message_en="An internal server error occurred."), 500
