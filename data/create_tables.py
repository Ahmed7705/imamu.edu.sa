# create_tables.py
import sqlite3
from pathlib import Path

DB_PATH = Path(__file__).parent / "data" / "awareness_training.db"

conn = sqlite3.connect(DB_PATH)
cur = conn.cursor()

# إنشاء جدول المستخدمين
cur.execute("""
CREATE TABLE IF NOT EXISTS Users (
    user_id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT,
    email TEXT UNIQUE,
    password TEXT
)
""")

# إنشاء جدول المحاكاة
cur.execute("""
CREATE TABLE IF NOT EXISTS Simulations (
    sim_id INTEGER PRIMARY KEY AUTOINCREMENT,
    title TEXT,
    is_phishing INTEGER DEFAULT 0
)
""")

# إنشاء جدول الإيميلات
cur.execute("""
CREATE TABLE IF NOT EXISTS Emails (
    email_id INTEGER PRIMARY KEY AUTOINCREMENT,
    sim_id INTEGER,
    sender TEXT,
    subject TEXT,
    body TEXT,
    correct_label INTEGER,
    FOREIGN KEY(sim_id) REFERENCES Simulations(sim_id)
)
""")

# نتائج الطالب
cur.execute("""
CREATE TABLE IF NOT EXISTS SimulationResults (
    result_id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER,
    sim_id INTEGER,
    score INTEGER,
    total INTEGER,
    timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY(user_id) REFERENCES Users(user_id),
    FOREIGN KEY(sim_id) REFERENCES Simulations(sim_id)
)
""")

# إجابات الطالب
cur.execute("""
CREATE TABLE IF NOT EXISTS Answers (
    answer_id INTEGER PRIMARY KEY AUTOINCREMENT,
    result_id INTEGER,
    email_id INTEGER,
    selected_label INTEGER,
    is_correct INTEGER,
    FOREIGN KEY(result_id) REFERENCES SimulationResults(result_id),
    FOREIGN KEY(email_id) REFERENCES Emails(email_id)
)
""")

conn.commit()
conn.close()
print("✅ Database tables created successfully!")
