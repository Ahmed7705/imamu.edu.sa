from pathlib import Path
import sqlite3

DB_PATH = Path(__file__).parent.parent / "data" / "awareness_training.db"

# ----------------------------------------
# اتصال بقاعدة البيانات مع تفعيل المفتاح الأجنبي
# ----------------------------------------
def get_conn():
    conn = sqlite3.connect(DB_PATH)
    conn.execute("PRAGMA foreign_keys = ON")
    return conn

# ----------------------------------------
# إنشاء الجداول إذا لم تكن موجودة
# ----------------------------------------
def create_tables(conn):
    # جدول المحاكاة
    conn.execute("""
    CREATE TABLE IF NOT EXISTS Simulations (
        sim_id INTEGER PRIMARY KEY AUTOINCREMENT,
        title TEXT UNIQUE,
        is_phishing INTEGER
    )
    """)
    # جدول الإيميلات
    conn.execute("""
    CREATE TABLE IF NOT EXISTS Emails (
        email_id INTEGER PRIMARY KEY AUTOINCREMENT,
        sim_id INTEGER,
        subject TEXT,
        body TEXT,
        FOREIGN KEY(sim_id) REFERENCES Simulations(sim_id)
    )
    """)
    conn.commit()

# ----------------------------------------
# التحقق من الأعمدة وإضافتها إذا كانت مفقودة
# ----------------------------------------
def ensure_email_columns(conn):
    cur = conn.cursor()
    cur.execute("PRAGMA table_info(Emails)")
    existing_columns = [col[1] for col in cur.fetchall()]

    if 'sender' not in existing_columns:
        cur.execute("ALTER TABLE Emails ADD COLUMN sender TEXT")
        print("➕ Added missing column: sender")

    if 'correct_label' not in existing_columns:
        cur.execute("ALTER TABLE Emails ADD COLUMN correct_label INTEGER")
        print("➕ Added missing column: correct_label")

    conn.commit()

# ----------------------------------------
# إنشاء أو جلب المحاكاة
# ----------------------------------------
def get_or_create_simulation(conn, title, is_phishing):
    cur = conn.cursor()
    cur.execute("SELECT sim_id FROM Simulations WHERE title = ?", (title,))
    row = cur.fetchone()
    if row:
        return row[0]
    cur.execute("INSERT INTO Simulations (title, is_phishing) VALUES (?, ?)", (title, is_phishing))
    conn.commit()
    return cur.lastrowid

# ----------------------------------------
# إدخال الإيميل إذا لم يكن موجودًا
# ----------------------------------------
def insert_email_if_missing(conn, sim_id, sender, subject, body, correct_label):
    cur = conn.cursor()
    cur.execute("SELECT email_id FROM Emails WHERE sim_id = ? AND subject = ?", (sim_id, subject))
    if cur.fetchone():
        return None
    cur.execute(
        "INSERT INTO Emails (sim_id, sender, subject, body, correct_label) VALUES (?, ?, ?, ?, ?)",
        (sim_id, sender, subject, body, correct_label)
    )
    conn.commit()
    return cur.lastrowid

# ----------------------------------------
# البرنامج الرئيسي
# ----------------------------------------
def main():
    with get_conn() as conn:
        create_tables(conn)
        ensure_email_columns(conn)  # ← التحقق من الأعمدة المفقودة وإضافتها

        # إنشاء محاكاة: 0 = حقيقي، 1 = تصيد
        s1 = get_or_create_simulation(conn, "Real Emails - Campus Services", 0)
        s2 = get_or_create_simulation(conn, "Fake Phishing Emails - Warning", 1)

        # قائمة الإيميلات
        emails = [
            (s1, 'registrar@imu.edu.sa', 'Class Registration Opens Tomorrow',
             "Dear Student,\n\nRegistration for the next semester opens tomorrow at 09:00.\nPlease use the university portal to select your courses.\n\nRegistrar Office", 0),
            (s1, 'it-support@imu.edu.sa', 'Password Reset Completed',
             "Hello,\n\nYour password reset request was processed successfully.\nIf this was not you, contact IT support immediately.\n\nIT Support", 0),
            (s1, 'library@imu.edu.sa', 'Overdue Book Notice',
             "Dear Student,\n\nYou have an overdue item from the campus library.\nPlease return or renew it within 3 days to avoid fines.\n\nLibrary Services", 0),
            (s1, 'Suggestions@sdaia.gov.sa', 'Invitation: National Cybersecurity Workshop',
             "Hello,\n\nWe invite you to attend the National Cybersecurity Workshop on December 15.\nPlease confirm your attendance through the official events portal.\n\nBest regards,\nEvents Team – SDAIA", 0),
            (s1, 'events@campuslife.edu', 'Volunteer Opportunity — Career Fair',
             "Join us as a volunteer at the upcoming career fair.\nSign-up link is available on the campus events page.", 0),
            (s2, 'support-google@security-alert.com', 'Action Required: Google Account Verification',
             "We detected suspicious activity on your Google account.\nVerify now to avoid suspension: http://verify-google-safe.example", 1),
            (s2, 'billing@bank-online-update.com', 'Unusual Transaction — Confirm Now',
             "We blocked an unusual transaction.\nPlease confirm your identity and card details here: http://bank-confirm.example", 1),
            (s2, 'noreply@zoom-update-secure.com', 'Zoom Security Notice: Verify Device',
             "A new device attempted to sign in to your Zoom account.\nVerify device now: http://zoom-verify.example", 1),
        ]

        for sim_id, sender, subject, body, label in emails:
            insert_email_if_missing(conn, sim_id, sender, subject, body, label)

        print("✅ Simulations and emails inserted successfully!")

# ----------------------------------------
# تشغيل البرنامج
# ----------------------------------------
if __name__ == "__main__":
    import sys
    import io
    # Set stdout to use UTF-8 encoding
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
    try:
        main()
        print("✅ Database initialization completed successfully!")
    except Exception as e:
        print(f"❌ Error: {e}")
