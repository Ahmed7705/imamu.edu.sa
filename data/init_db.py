import sqlite3
from pathlib import Path

DB_PATH = Path(__file__).resolve().parent / "awareness_training.db"
conn = sqlite3.connect(DB_PATH)
cur = conn.cursor()

# جدول المستخدمين
cur.execute("""
CREATE TABLE IF NOT EXISTS Users (
    user_id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    email TEXT UNIQUE NOT NULL,
    password TEXT NOT NULL
);
""")

# جدول المحاكاة
cur.execute("""
CREATE TABLE IF NOT EXISTS Simulations (
    sim_id INTEGER PRIMARY KEY AUTOINCREMENT,
    title TEXT NOT NULL,
    is_phishing INTEGER NOT NULL
);
""")

# جدول الإيميلات لكل محاكاة
cur.execute("""
CREATE TABLE IF NOT EXISTS Emails (
    email_id INTEGER PRIMARY KEY AUTOINCREMENT,
    sim_id INTEGER,
    subject TEXT,
    body TEXT,
    correct_label INTEGER,
    FOREIGN KEY(sim_id) REFERENCES Simulations(sim_id)
);
""")

# جدول نتائج الطلاب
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
);
""")

# جدول الإجابات
cur.execute("""
CREATE TABLE IF NOT EXISTS Answers (
    answer_id INTEGER PRIMARY KEY AUTOINCREMENT,
    result_id INTEGER,
    email_id INTEGER,
    selected_label INTEGER,
    is_correct INTEGER,
    FOREIGN KEY(result_id) REFERENCES SimulationResults(result_id),
    FOREIGN KEY(email_id) REFERENCES Emails(email_id)
);
""")

# بيانات تجريبية
cur.execute("INSERT OR IGNORE INTO Users (name, email, password) VALUES ('Sara', 'sara@example.com', '12345');")
cur.execute("INSERT OR IGNORE INTO Users (name, email, password) VALUES ('Ali', 'ali@example.com', '12345');")

conn.commit()
conn.close()

print("✅ Database initialized successfully!")