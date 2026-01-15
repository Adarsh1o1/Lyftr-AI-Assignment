# app/storage.py
from datetime import datetime
import sqlite3

def save_message(conn, msg):
    try:
        conn.execute(
            """INSERT INTO messages 
            (message_id, from_msisdn, to_msisdn, ts, text, created_at)
            VALUES (?, ?, ?, ?, ?, ?)""",
            (
                msg["message_id"],
                msg["from"],
                msg["to"],
                msg["ts"],
                msg.get("text"),
                datetime.utcnow().isoformat() + "Z",
            )
        )
        conn.commit()
        return "created"
    except sqlite3.IntegrityError:
        return "duplicate"




