import sqlite3
from pathlib import Path

DB_PATH = Path(__file__).resolve().parent / "awareness_training.db"

emails = [
    (1, 'registrar@imu.edu.sa', 'Class Registration Opens Tomorrow',
     "Dear Student,\n\nRegistration for the next semester opens tomorrow at 09:00.\nPlease use the university portal to select your courses.\n\nRegistrar Office", 0),

    (1, 'it-support@imu.edu.sa', 'Password Reset Completed',
     "Hello,\n\nYour password reset request was processed successfully.\nIf this was not you, contact IT support immediately.\n\nIT Support", 0),

    (1, 'library@imu.edu.sa', 'Overdue Book Notice',
     "Dear Student,\n\nYou have an overdue item from the campus library.\nPlease return or renew it within 3 days to avoid fines.\n\nLibrary Services", 0),

    (1, 'Suggestions@sdaia.gov.sa', 'Invitation: National Cybersecurity Workshop',
     "Hello,\n\nWe invite you to attend the National Cybersecurity Workshop on December 15.\nPlease confirm your attendance through the official events portal.\n\nBest regards,\nSDAIA Events Team", 0),

    (1, 'events@campuslife.edu', 'Volunteer Opportunity — Career Fair',
     "Join us as a volunteer at the upcoming career fair.\nSign-up link is available on the campus events page.", 0),

    (1, 'support-google@security-alert.com', 'Action Required: Google Account Verification',
     "We detected suspicious activity on your Google account.\nVerify now to avoid suspension:\nhttp://verify-google-safe.example", 1),

    (1, 'billing@bank-online-update.com', 'Unusual Transaction — Confirm Now',
     "We blocked an unusual transaction.\nPlease confirm your identity here:\nhttp://bank-confirm.example", 1),

    (1, 'noreply@zoom-update-secure.com', 'Zoom Security Notice: Verify Device',
     "A new device attempted to sign in to your Zoom account.\nVerify device now:\nhttp://zoom-verify.example", 1),
]


def add_emails():
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()

    for sim_id, sender, subject, body, label in emails:
        cur.execute("""
            INSERT INTO Emails (sim_id, sender, subject, body, correct_label)
            VALUES (?, ?, ?, ?, ?)
        """, (sim_id, sender, subject, body, label))

    conn.commit()
    conn.close()
    print("✅ Emails added successfully!")

if __name__ == "__main__":
  add_emails()
