"""SQLite database: connection handling, schema creation, and idempotent seeding."""
import json
import os
import sqlite3

from . import DATA_DIR, DB_PATH


def get_connection():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def _load_json(filename):
    path = os.path.join(DATA_DIR, filename)
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def init_db():
    """Create tables and seed medicine/doctor data on first run. Safe to call repeatedly."""
    conn = get_connection()
    try:
        conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS medicines (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                brand TEXT NOT NULL,
                generic TEXT NOT NULL,
                company TEXT,
                type TEXT,
                price_bdt TEXT,
                usage_bn TEXT,
                usage_en TEXT,
                dosage TEXT,
                warning_bn TEXT,
                warning_en TEXT
            );

            CREATE TABLE IF NOT EXISTS doctors (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                name_en TEXT,
                specialty TEXT,
                specialty_bn TEXT,
                degree TEXT,
                hospital TEXT,
                district TEXT,
                chamber TEXT,
                hours TEXT,
                fee_bdt INTEGER,
                phone TEXT
            );

            CREATE TABLE IF NOT EXISTS history (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                created_at TEXT NOT NULL DEFAULT (datetime('now', 'localtime')),
                symptoms_text TEXT NOT NULL,
                matched_symptoms TEXT,
                result_disease TEXT,
                confidence REAL,
                advice TEXT,
                red_flag INTEGER NOT NULL DEFAULT 0
            );
            """
        )

        if conn.execute("SELECT COUNT(*) FROM medicines").fetchone()[0] == 0:
            medicines = _load_json("medicines.json")
            conn.executemany(
                """INSERT INTO medicines
                   (brand, generic, company, type, price_bdt, usage_bn, usage_en,
                    dosage, warning_bn, warning_en)
                   VALUES (:brand, :generic, :company, :type, :price_bdt, :usage_bn,
                           :usage_en, :dosage, :warning_bn, :warning_en)""",
                medicines,
            )

        if conn.execute("SELECT COUNT(*) FROM doctors").fetchone()[0] == 0:
            doctors = _load_json("doctors.json")
            conn.executemany(
                """INSERT INTO doctors
                   (name, name_en, specialty, specialty_bn, degree, hospital,
                    district, chamber, hours, fee_bdt, phone)
                   VALUES (:name, :name_en, :specialty, :specialty_bn, :degree,
                           :hospital, :district, :chamber, :hours, :fee_bdt, :phone)""",
                doctors,
            )

        conn.commit()
    finally:
        conn.close()


# ---------------------------------------------------------------- queries

def search_medicines(query=""):
    conn = get_connection()
    try:
        if query:
            like = f"%{query}%"
            rows = conn.execute(
                """SELECT * FROM medicines
                   WHERE brand LIKE ? OR generic LIKE ? OR usage_bn LIKE ?
                      OR usage_en LIKE ? OR company LIKE ?
                   ORDER BY brand""",
                (like, like, like, like, like),
            ).fetchall()
        else:
            rows = conn.execute("SELECT * FROM medicines ORDER BY brand").fetchall()
        return [dict(r) for r in rows]
    finally:
        conn.close()


def get_medicines_by_brands(brands):
    if not brands:
        return []
    conn = get_connection()
    try:
        placeholders = ",".join("?" * len(brands))
        rows = conn.execute(
            f"SELECT * FROM medicines WHERE brand IN ({placeholders})", brands
        ).fetchall()
        found = {r["brand"]: dict(r) for r in rows}
        # preserve the disease's suggested order
        return [found[b] for b in brands if b in found]
    finally:
        conn.close()


def search_doctors(district="", specialty=""):
    conn = get_connection()
    try:
        sql = "SELECT * FROM doctors WHERE 1=1"
        params = []
        if district:
            sql += " AND district = ?"
            params.append(district)
        if specialty:
            sql += " AND specialty = ?"
            params.append(specialty)
        sql += " ORDER BY district, name_en"
        rows = conn.execute(sql, params).fetchall()
        return [dict(r) for r in rows]
    finally:
        conn.close()


def get_doctor_filters():
    conn = get_connection()
    try:
        districts = [r[0] for r in conn.execute(
            "SELECT DISTINCT district FROM doctors ORDER BY district")]
        specialties = [r[0] for r in conn.execute(
            "SELECT DISTINCT specialty FROM doctors ORDER BY specialty")]
        return districts, specialties
    finally:
        conn.close()


def save_history(symptoms_text, matched_symptoms, result_disease, confidence,
                 advice, red_flag):
    conn = get_connection()
    try:
        conn.execute(
            """INSERT INTO history
               (symptoms_text, matched_symptoms, result_disease, confidence,
                advice, red_flag)
               VALUES (?, ?, ?, ?, ?, ?)""",
            (symptoms_text, matched_symptoms, result_disease, confidence,
             advice, int(bool(red_flag))),
        )
        conn.commit()
    finally:
        conn.close()


def get_history(limit=100):
    conn = get_connection()
    try:
        rows = conn.execute(
            "SELECT * FROM history ORDER BY id DESC LIMIT ?", (limit,)
        ).fetchall()
        return [dict(r) for r in rows]
    finally:
        conn.close()


def delete_history_entry(entry_id):
    conn = get_connection()
    try:
        cur = conn.execute("DELETE FROM history WHERE id = ?", (entry_id,))
        conn.commit()
        return cur.rowcount > 0
    finally:
        conn.close()


def clear_history():
    conn = get_connection()
    try:
        conn.execute("DELETE FROM history")
        conn.commit()
    finally:
        conn.close()
