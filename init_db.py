import sqlite3
import sys
from pathlib import Path

# Set console output encoding to UTF-8
if sys.stdout.encoding != 'utf-8':
    import io
    import sys
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')
    sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding='utf-8', errors='replace')

# Set up database path
DB_PATH = Path(__file__).parent / "data" / "awareness_training.db"
DB_PATH.parent.mkdir(parents=True, exist_ok=True)

# Connect to SQLite database
conn = sqlite3.connect(DB_PATH)
conn.row_factory = sqlite3.Row
conn.execute("PRAGMA foreign_keys = ON")

print(f"Creating database at: {DB_PATH}")

# Create tables
print("Creating tables...")
conn.executescript("""
-- Users table
CREATE TABLE IF NOT EXISTS Users (
    user_id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT,
    email TEXT UNIQUE,
    password TEXT
);

-- Simulations table
CREATE TABLE IF NOT EXISTS Simulations (
    sim_id INTEGER PRIMARY KEY AUTOINCREMENT,
    title TEXT UNIQUE,
    is_phishing INTEGER DEFAULT 0
);

-- Emails table
CREATE TABLE IF NOT EXISTS Emails (
    email_id INTEGER PRIMARY KEY AUTOINCREMENT,
    sim_id INTEGER,
    sender TEXT,
    subject TEXT,
    body TEXT,
    correct_label INTEGER,
    FOREIGN KEY(sim_id) REFERENCES Simulations(sim_id)
);

-- Simulation Results table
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

-- Answers table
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

# Add sample data
print("Adding sample data...")

# Add admin user
conn.execute("""
    INSERT OR IGNORE INTO Users (name, email, password) 
    VALUES (?, ?, ?)
""", ("Admin", "admin@imu.edu.sa", "123"))

# Add simulations
simulations = [
    ("Real Emails - Campus Services", 0),
    ("Fake Phishing Emails - Warning", 1)
]

for title, is_phishing in simulations:
    conn.execute("""
        INSERT OR IGNORE INTO Simulations (title, is_phishing)
        VALUES (?, ?)
    """, (title, is_phishing))

# Get simulation IDs
sims = {}
for row in conn.execute("SELECT sim_id, title FROM Simulations"):
    sims[row['title']] = row['sim_id']

# Add emails
emails = [
    (sims["Real Emails - Campus Services"], 'registrar@imu.edu.sa', 'Class Registration Opens Tomorrow',
     "Dear Student,\n\nRegistration for the next semester opens tomorrow at 09:00.\nPlease use the university portal to select your courses.\n\nRegistrar Office", 0),
    
    (sims["Real Emails - Campus Services"], 'it-support@imu.edu.sa', 'Password Reset Completed',
     "Hello,\n\nYour password reset request was processed successfully.\nIf this was not you, contact IT support immediately.\n\nIT Support", 0),
    
    (sims["Real Emails - Campus Services"], 'library@imu.edu.sa', 'Overdue Book Notice',
     "Dear Student,\n\nYou have an overdue item from the campus library.\nPlease return or renew it within 3 days to avoid fines.\n\nLibrary Services", 0),
    
    (sims["Real Emails - Campus Services"], 'Suggestions@sdaia.gov.sa', 'Invitation: National Cybersecurity Workshop',
     "Hello,\n\nWe invite you to attend the National Cybersecurity Workshop on December 15.\nPlease confirm your attendance through the official events portal.\n\nBest regards,\nEvents Team – SDAIA", 0),
    
    (sims["Fake Phishing Emails - Warning"], 'support-google@security-alert.com', 'Action Required: Google Account Verification',
     "We detected suspicious activity on your Google account.\nVerify now to avoid suspension: http://verify-google-safe.example", 1),
    
    (sims["Fake Phishing Emails - Warning"], 'billing@bank-online-update.com', 'Unusual Transaction — Confirm Now',
     "We blocked an unusual transaction.\nPlease confirm your identity and card details here: http://bank-confirm.example", 1),
    
    (sims["Fake Phishing Emails - Warning"], 'noreply@zoom-update-secure.com', 'Zoom Security Notice: Verify Device',
     "A new device attempted to sign in to your Zoom account.\nVerify device now: http://zoom-verify.example", 1)
]

for sim_id, sender, subject, body, label in emails:
    conn.execute("""
        INSERT OR IGNORE INTO Emails (sim_id, sender, subject, body, correct_label)
        VALUES (?, ?, ?, ?, ?)
    """, (sim_id, sender, subject, body, label))

# Commit changes and close connection
conn.commit()
conn.close()

print("[SUCCESS] Database initialized successfully!")
print("You can now run the application with: python app.py")
