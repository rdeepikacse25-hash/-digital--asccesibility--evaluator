
import sqlite3
import json
from pathlib import Path
from datetime import datetime


# Database file location
DB_PATH = Path(__file__).parent / "accessibility.db"


# -----------------------------------------
# DATABASE CONNECTION
# -----------------------------------------

def get_connection():
    connection = sqlite3.connect(DB_PATH)
    connection.row_factory = sqlite3.Row
    return connection


# -----------------------------------------
# CREATE DATABASE TABLE
# -----------------------------------------

def initialize_database():
    connection = get_connection()
    try:
        connection.execute("""
            CREATE TABLE IF NOT EXISTS scans (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                url TEXT NOT NULL,
                score INTEGER,
                total_issues INTEGER,
                result_json TEXT,
                created_at TEXT
            )
        """)
        connection.commit()
    finally:
        connection.close()


# -----------------------------------------
# SAVE SCAN RESULT
# -----------------------------------------

def save_scan(result):
    connection = get_connection()
    try:
        url = result.get("url", "")
        score = result.get("accessibility_score")
        if score is None:
            score = result.get("score")
        total_issues = result.get("total_issues", 0)
        result_json = json.dumps(result, default=str)
        created_at = datetime.now().isoformat(timespec="seconds")

        connection.execute("""
            INSERT INTO scans
            (
                url,
                score,
                total_issues,
                result_json,
                created_at
            )
            VALUES (?, ?, ?, ?, ?)
        """, (
            url,
            score,
            total_issues,
            result_json,
            created_at
        ))
        connection.commit()
    finally:
        connection.close()


# -----------------------------------------
# GET ALL SCAN HISTORY
# -----------------------------------------

def get_all_scans():
    connection = get_connection()
    try:
        rows = connection.execute("""
            SELECT
                id,
                url,
                score,
                total_issues,
                created_at
            FROM scans
            ORDER BY id DESC
        """).fetchall()
        return [dict(row) for row in rows]
    finally:
        connection.close()


# -----------------------------------------
# GET ONE PREVIOUS SCAN
# -----------------------------------------

def get_scan_by_id(scan_id):
    connection = get_connection()
    try:
        row = connection.execute("""
            SELECT *
            FROM scans
            WHERE id = ?
        """, (scan_id,)).fetchone()

        if row is None:
            return None

        scan = dict(row)
        raw_json = scan.pop("result_json", None)
        if raw_json:
            try:
                scan["result"] = json.loads(raw_json)
            except (json.JSONDecodeError, TypeError):
                scan["result"] = {}
        else:
            scan["result"] = {}

        return scan
    finally:
        connection.close()


# -----------------------------------------
# DELETE ONE SCAN
# -----------------------------------------

def delete_scan(scan_id):
    connection = get_connection()
    try:
        cursor = connection.execute("""
            DELETE FROM scans
            WHERE id = ?
        """, (scan_id,))
        connection.commit()
        return cursor.rowcount > 0
    finally:
        connection.close()


# -----------------------------------------
# CLEAR ALL SCAN HISTORY
# -----------------------------------------

def clear_all_scans():
    connection = get_connection()
    try:
        connection.execute("DELETE FROM scans")
        connection.commit()
    finally:
        connection.close()

