import sqlite3
import os
import hashlib
from datetime import datetime

DB_PATH = os.path.join(os.path.dirname(__file__), "fraud_data.db")

def get_conn():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def hash_password(password):
    return hashlib.sha256(password.encode()).hexdigest()

def init_db():
    with get_conn() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS transactions (
                id          INTEGER PRIMARY KEY AUTOINCREMENT,
                timestamp   TEXT    NOT NULL,
                amount      REAL    NOT NULL,
                payer_bal   REAL    NOT NULL,
                payee_bal   REAL    NOT NULL,
                txn_type    TEXT    NOT NULL,
                is_fraud    INTEGER NOT NULL,
                confidence  REAL    NOT NULL,
                location    TEXT    DEFAULT 'Unknown',
                device      TEXT    DEFAULT 'Mobile',
                txn_hour    INTEGER DEFAULT 12,
                time_period TEXT    DEFAULT 'Day',
                txn_freq    INTEGER DEFAULT 1
            )
        """)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS users (
                id       INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT    UNIQUE NOT NULL,
                password TEXT    NOT NULL,
                role     TEXT    DEFAULT 'user'
            )
        """)
        for col, defn in [
            ("location",    "TEXT DEFAULT 'Unknown'"),
            ("device",      "TEXT DEFAULT 'Mobile'"),
            ("txn_hour",    "INTEGER DEFAULT 12"),
            ("time_period", "TEXT DEFAULT 'Day'"),
            ("txn_freq",    "INTEGER DEFAULT 1"),
        ]:
            try:
                conn.execute(f"ALTER TABLE transactions ADD COLUMN {col} {defn}")
            except Exception:
                pass
        try:
            conn.execute("INSERT INTO users (username, password, role) VALUES (?,?,?)",
                         ("admin", hash_password("admin123"), "admin"))
        except Exception:
            pass
        # ── Alerts table ────────────────────────────────────────────────────
        conn.execute("""
            CREATE TABLE IF NOT EXISTS alerts (
                id         INTEGER PRIMARY KEY AUTOINCREMENT,
                timestamp  TEXT    NOT NULL,
                level      TEXT    NOT NULL DEFAULT 'HIGH',
                title      TEXT    NOT NULL,
                message    TEXT    NOT NULL,
                is_read    INTEGER NOT NULL DEFAULT 0,
                txn_id     INTEGER
            )
        """)
        conn.commit()
    print(f"Database ready at {DB_PATH}")

def verify_user(username, password):
    with get_conn() as conn:
        row = conn.execute(
            "SELECT * FROM users WHERE username=? AND password=?",
            (username, hash_password(password))
        ).fetchone()
    return dict(row) if row else None

def insert_transaction(timestamp, amount, payer_bal, payee_bal, txn_type,
                       is_fraud, confidence, location='Unknown', device='Mobile',
                       txn_hour=12, time_period='Day', txn_freq=1):
    with get_conn() as conn:
        conn.execute("""
            INSERT INTO transactions
              (timestamp, amount, payer_bal, payee_bal, txn_type,
               is_fraud, confidence, location, device, txn_hour, time_period, txn_freq)
            VALUES (?,?,?,?,?,?,?,?,?,?,?,?)
        """, (timestamp, amount, payer_bal, payee_bal, txn_type,
              int(is_fraud), confidence, location, device, txn_hour, time_period, txn_freq))
        conn.commit()

def get_recent_transactions(limit=50):
    with get_conn() as conn:
        rows = conn.execute(
            "SELECT * FROM transactions ORDER BY id DESC LIMIT ?", (limit,)
        ).fetchall()
    return [dict(r) for r in rows]

def get_stats():
    with get_conn() as conn:
        row = conn.execute("""
            SELECT COUNT(*) AS total, SUM(is_fraud) AS fraud_count,
                   ROUND(AVG(is_fraud)*100,1) AS fraud_rate
            FROM transactions
        """).fetchone()
    return dict(row) if row else {"total": 0, "fraud_count": 0, "fraud_rate": 0.0}

def get_chart_data():
    with get_conn() as conn:
        timeline = [dict(r) for r in conn.execute(
            "SELECT timestamp, amount, is_fraud FROM transactions ORDER BY id DESC LIMIT 15"
        ).fetchall()]
        by_hour = [dict(r) for r in conn.execute(
            "SELECT time_period AS txn_hour, COUNT(*) as total, SUM(is_fraud) as fraud FROM transactions GROUP BY time_period ORDER BY total DESC"
        ).fetchall()]
        by_loc = [dict(r) for r in conn.execute(
            "SELECT location, COUNT(*) as total, SUM(is_fraud) as fraud FROM transactions GROUP BY location ORDER BY total DESC LIMIT 6"
        ).fetchall()]
    return {"timeline": list(reversed(timeline)), "by_hour": by_hour, "by_location": by_loc}

def create_alert(title, message, level='HIGH', txn_id=None):
    ts = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    with get_conn() as conn:
        conn.execute(
            "INSERT INTO alerts (timestamp, level, title, message, txn_id) VALUES (?,?,?,?,?)",
            (ts, level, title, message, txn_id)
        )
        conn.commit()

def get_alerts(limit=50):
    with get_conn() as conn:
        rows = conn.execute(
            "SELECT * FROM alerts ORDER BY id DESC LIMIT ?", (limit,)
        ).fetchall()
    return [dict(r) for r in rows]

def get_unread_count():
    with get_conn() as conn:
        row = conn.execute("SELECT COUNT(*) as cnt FROM alerts WHERE is_read=0").fetchone()
    return row['cnt'] if row else 0

def mark_all_read():
    with get_conn() as conn:
        conn.execute("UPDATE alerts SET is_read=1")
        conn.commit()

def delete_alert(alert_id):
    with get_conn() as conn:
        conn.execute("DELETE FROM alerts WHERE id=?", (alert_id,))
        conn.commit()
