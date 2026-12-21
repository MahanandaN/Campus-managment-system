from flask import Flask, render_template, request, jsonify, send_file
import sqlite3
import os
import textwrap
from datetime import datetime
from io import BytesIO

from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas
from send_email import send_complaint_email
from incharge_emails import DOMAIN_INCHARGE_EMAILS


app = Flask(__name__)


# =====================================
# DATABASE CONFIGURATION
# =====================================

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

DATABASE_DIR = os.path.join(BASE_DIR, "database")

os.makedirs(DATABASE_DIR, exist_ok=True)

DATABASE = os.path.join(DATABASE_DIR, "campus.db")


COMPLAINT_CATEGORIES = [
    "Lab",
    "Library",
    "Hostel",
    "Bus",
    "Electricity",
    "Water",
    "Cleanliness (Xerox and Record)",
    "Other"
]

ALLOWED_STATUSES = [
    "Pending",
    "In Progress",
    "Resolved"
]

# =====================================
# DOMAIN INCHARGES
# =====================================

DOMAIN_INCHARGES = {
    "Lab": {
        "name": "Anil",
        "phone": "8867290796"
    },
    "Library": {
        "name": "Pradeep Nayak",
        "phone": "934177775"
    },
    "Hostel": {
        "name": "Shivanand",
        "phone": "9164278888"
    },
    "Bus": {
        "name": "Chetan Mitra",
        "phone": "8105466964"
    },
    "Electricity": {
        "name": "Sangappa",
        "phone": "990121301"
    },
    "Water": {
        "name": "Ambika",
        "phone": "6363770986"
    },
    "Cleanliness": {
        "name": "Somashekharayya",
        "phone": "9740421099"
    },
    "Cleanliness (Xerox and Record)": {
        "name": "Somashekharayya",
        "phone": "9740421099"
    },
    "Other": {
        "name": "Bhavana",
        "phone": "9483014420"
    }
}


def get_db():
    conn = sqlite3.connect(DATABASE)
    conn.row_factory = sqlite3.Row
    return conn


# =====================================
# CREATE DATABASE TABLES
# =====================================

def create_database():

    os.makedirs(os.path.dirname(DATABASE), exist_ok=True)

    conn = get_db()

    try:

        conn.execute("""
            CREATE TABLE IF NOT EXISTS complaints (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                student TEXT NOT NULL,
                usn TEXT NOT NULL,
                phone TEXT NOT NULL,
                department TEXT NOT NULL,
                category TEXT NOT NULL,
                location TEXT NOT NULL,
                description TEXT NOT NULL,
                registered_date TEXT NOT NULL,
                status TEXT DEFAULT 'Pending',
                assigned_incharge TEXT,
                incharge_phone TEXT,
                solved_date TEXT
            )
        """)

        # Migrate existing database safely
        existing_columns = [
            row["name"]
            for row in conn.execute(
                "PRAGMA table_info(complaints)"
            ).fetchall()
        ]

        if "assigned_incharge" not in existing_columns:
            conn.execute("""
                ALTER TABLE complaints
                ADD COLUMN assigned_incharge TEXT
            """)

        if "incharge_phone" not in existing_columns:
            conn.execute("""
                ALTER TABLE complaints
                ADD COLUMN incharge_phone TEXT
            """)

        if "solved_date" not in existing_columns:
            conn.execute("""
                ALTER TABLE complaints
                ADD COLUMN solved_date TEXT
            """)

        # Notifications table
        conn.execute("""
            CREATE TABLE IF NOT EXISTS notifications (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                complaint_id INTEGER NOT NULL,
                usn TEXT NOT NULL,
                message TEXT NOT NULL,
                created_date TEXT NOT NULL,
                is_read INTEGER DEFAULT 0
            )
        """)

        # Feedback table
        conn.execute("""
            CREATE TABLE IF NOT EXISTS feedback (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                complaint_id INTEGER UNIQUE NOT NULL,
                usn TEXT NOT NULL,
                rating INTEGER NOT NULL,
                comments TEXT NOT NULL,
                feedback_date TEXT NOT NULL
            )
        """)

        # Assign incharges to older complaints that have no assignment
        for category, details in DOMAIN_INCHARGES.items():

            conn.execute("""
                UPDATE complaints
                SET assigned_incharge = ?,
                    incharge_phone = ?
                WHERE category = ?
                  AND (
                    assigned_incharge IS NULL
                    OR assigned_incharge = ''
                  )
            """, (
                details["name"],
                details["phone"],
                category
            ))

        conn.commit()

        print("Database and tables created successfully!")

    finally:
        conn.close()


# =====================================
# HOME PAGE
# =====================================

@app.route("/")
def home():
    return render_template("index.html")


# ==================================

@app.route("/api/complaints", methods=["POST"])
def submit_complaint():

    data = request.get_json(silent=True) or {}

    required_fields = [
        "student", "usn", "phone", "department",
        "category", "location", "description"
    ]

    for field in required_fields:
        if not isinstance(data.get(field), str) or not data[field].strip():
            return jsonify({
                "success": False,
                "message": f"{field} is required."
            }), 400

    category = data["category"].strip()

    if category not in COMPLAINT_CATEGORIES:
        return jsonify({
            "success": False,
            "message": "Invalid complaint category."
        }), 400

    incharge = DOMAIN_INCHARGES.get(
        category, DOMAIN_INCHARGES["Other"]
    )

    assigned_incharge = incharge["name"]
    incharge_phone = incharge["phone"]

    registered_date = datetime.now().strftime(
        "%Y-%m-%d %H:%M:%S"
    )

    conn = get_db()

    try:
        cursor = conn.execute("""
            INSERT INTO complaints (
                student, usn, phone, department, category,
                location, description, registered_date,
                status, assigned_incharge, incharge_phone
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            data["student"].strip(),
            data["usn"].strip(),
            data["phone"].strip(),
            data["department"].strip(),
            category,
            data["location"].strip(),
            data["description"].strip(),
            registered_date,
            "Pending",
            assigned_incharge,
            incharge_phone
        ))

        complaint_id = cursor.lastrowid
        conn.commit()
        

        # Send email after complaint is saved
        incharge_email = DOMAIN_INCHARGE_EMAILS.get(
            category,
            DOMAIN_INCHARGE_EMAILS.get("Other")
        )

        if incharge_email:
            try:
                send_complaint_email(
                    incharge_email,
                    complaint_id,
                    data["student"].strip(),
                    data["department"].strip(),
                    category,
                    data["location"].strip(),
                    data["description"].strip()
                )
            except Exception as email_error:
                print("Email sending failed:", email_error)

        return jsonify({
            "success": True,
            "complaint_id": complaint_id,
            "assigned_incharge": assigned_incharge,
            "incharge_phone": incharge_phone,
            "message": "Complaint registered successfully!"
        }), 201

    except sqlite3.Error as error:
        conn.rollback()
        print("Database error:", error)

        return jsonify({
            "success": False,
            "message": "Database error. Please try again."
        }), 500

    finally:
        conn.close()


    # Automatically assign complaint to domain incharge
    incharge = DOMAIN_INCHARGES.get(
        category,
        DOMAIN_INCHARGES["Other"]
    )

    assigned_incharge = incharge["name"]
    incharge_phone = incharge["phone"]

    registered_date = datetime.now().strftime(
        "%Y-%m-%d %H:%M:%S"
    )

    conn = get_db()

    try:

        cursor = conn.execute("""
            INSERT INTO complaints (
                student,
                usn,
                phone,
                department,
                category,
                location,
                description,
                registered_date,
                status,
                assigned_incharge,
                incharge_phone
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            data["student"].strip(),
            data["usn"].strip(),
            data["phone"].strip(),
            data["department"].strip(),
            category,
            data["location"].strip(),
            data["description"].strip(),
            registered_date,
            "Pending",
            assigned_incharge,
            incharge_phone
        ))

        complaint_id = cursor.lastrowid
        incharge_email = DOMAIN_INCHARGE_EMAILS.get(
    category,
    DOMAIN_INCHARGE_EMAILS.get("Other")
)
        incharge_email = DOMAIN_INCHARGE_EMAILS.get(category, DOMAIN_INCHARGE_EMAILS["Other"])
# Send email after complaint is saved


        conn.commit()
        


    except sqlite3.Error as error:

        conn.rollback()

        print("Database error:", error)

        return jsonify({
            "success": False,
            "message": "Database error. Please try again."
        }), 500

    finally:
        conn.close()


# =====================================
# GET ALL COMPLAINTS
# =====================================

@app.route("/api/complaints", methods=["GET"])
def get_complaints():

    conn = get_db()

    try:

        complaints = conn.execute("""
            SELECT * FROM complaints
            ORDER BY id DESC
        """).fetchall()

        return jsonify([
            dict(row) for row in complaints
        ])

    finally:
        conn.close()


# =====================================
# UPDATE COMPLAINT STATUS AND INCHARGE
# =====================================

@app.route(
    "/api/complaints/<int:complaint_id>",
    methods=["PATCH"]
)
def update_complaint(complaint_id):

    data = request.get_json(silent=True) or {}

    status = data.get("status")

    if status not in ALLOWED_STATUSES:

        return jsonify({
            "success": False,
            "message": "Invalid complaint status."
        }), 400

    conn = get_db()

    try:

        complaint = conn.execute("""
            SELECT * FROM complaints
            WHERE id = ?
        """, (complaint_id,)).fetchone()

        if complaint is None:

            return jsonify({
                "success": False,
                "message": "Complaint not found."
            }), 404

        old_status = complaint["status"]
        old_incharge = complaint["assigned_incharge"] or ""

        # Preserve automatic assignment unless admin changes it
        if "assigned_incharge" in data:

            incharge = data["assigned_incharge"]

            if not isinstance(incharge, str):

                return jsonify({
                    "success": False,
                    "message": "Invalid incharge name."
                }), 400

            incharge = incharge.strip()

        else:
            incharge = old_incharge

        # Find phone for the selected incharge
        default_incharge = DOMAIN_INCHARGES.get(
            complaint["category"],
            DOMAIN_INCHARGES["Other"]
        )

        if incharge == default_incharge["name"]:
            incharge_phone = default_incharge["phone"]
        elif incharge == old_incharge:
            incharge_phone = complaint["incharge_phone"] or ""
        else:
            incharge_phone = ""

        # Preserve original solved date if already resolved
        if status == "Resolved":

            solved_date = (
                complaint["solved_date"]
                or datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            )

        else:
            solved_date = None

        # Update complaint
        conn.execute("""
            UPDATE complaints
            SET status = ?,
                assigned_incharge = ?,
                incharge_phone = ?,
                solved_date = ?
            WHERE id = ?
        """, (
            status,
            incharge,
            incharge_phone,
            solved_date,
            complaint_id
        ))

        # Create notification only when something changes
        if status != old_status or incharge != old_incharge:

            notification_message = (
                f"Your complaint #{complaint_id} "
                f"status is now {status}."
            )

            if incharge != old_incharge and incharge:

                notification_message += (
                    f" Assigned incharge: {incharge}."
                )

            conn.execute("""
                INSERT INTO notifications (
                    complaint_id,
                    usn,
                    message,
                    created_date
                )
                VALUES (?, ?, ?, ?)
            """, (
                complaint_id,
                complaint["usn"],
                notification_message,
                datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            ))

        conn.commit()

        return jsonify({
            "success": True,
            "message": "Complaint updated successfully!"
        })

    except sqlite3.Error as error:

        conn.rollback()

        print("Update error:", error)

        return jsonify({
            "success": False,
            "message": "Unable to update complaint."
        }), 500

    finally:
        conn.close()


# =====================================
# GET NOTIFICATIONS
# =====================================

@app.route("/api/notifications", methods=["GET"])
def get_notifications():

    conn = get_db()

    try:

        notifications = conn.execute("""
            SELECT * FROM notifications
            ORDER BY id DESC
        """).fetchall()

        return jsonify([
            dict(row) for row in notifications
        ])

    finally:
        conn.close()



# =====================================
# ANALYTICS AND REPORTS
# =====================================

@app.route("/api/analytics", methods=["GET"])
def get_analytics():

    conn = get_db()

    try:

        # Total complaints
        total = conn.execute("""
            SELECT COUNT(*) FROM complaints
        """).fetchone()[0]

        # Pending complaints
        pending = conn.execute("""
            SELECT COUNT(*) FROM complaints
            WHERE status = 'Pending'
        """).fetchone()[0]

        # In progress complaints
        in_progress = conn.execute("""
            SELECT COUNT(*) FROM complaints
            WHERE status = 'In Progress'
        """).fetchone()[0]

        # Resolved complaints
        resolved = conn.execute("""
            SELECT COUNT(*) FROM complaints
            WHERE status = 'Resolved'
        """).fetchone()[0]

        # Resolution percentage
        resolution_rate = (
            (resolved / total) * 100 if total > 0 else 0
        )

        # Category-wise complaints
        category_wise = conn.execute("""
            SELECT category, COUNT(*) AS count
            FROM complaints
            GROUP BY category
            ORDER BY count DESC
        """).fetchall()

        # Department-wise complaints
        department_wise = conn.execute("""
            SELECT department, COUNT(*) AS count
            FROM complaints
            GROUP BY department
            ORDER BY count DESC
        """).fetchall()

        # Feedback statistics
        feedback = conn.execute("""
            SELECT
                COUNT(*) AS total_feedback,
                ROUND(AVG(rating), 2) AS average_rating
            FROM feedback
        """).fetchone()

        return jsonify({

            "success": True,

            "total": total,
            "pending": pending,
            "in_progress": in_progress,
            "resolved": resolved,

            "resolution_rate": round(
                resolution_rate, 2
            ),

            "category_wise": [
                dict(row) for row in category_wise
            ],

            "department_wise": [
                dict(row) for row in department_wise
            ],

            "total_feedback": feedback["total_feedback"],
            "average_rating": feedback["average_rating"] or 0

        })

    except sqlite3.Error as error:

        print("Analytics error:", error)

        return jsonify({
            "success": False,
            "message": "Unable to load analytics."
        }), 500

    finally:
        conn.close()

# =====================================
# GENERATE PDF COMPLAINT RECEIPT
# =====================================

@app.route("/receipt/<int:complaint_id>")
def generate_receipt(complaint_id):

    conn = get_db()

    try:

        complaint = conn.execute("""
            SELECT * FROM complaints
            WHERE id = ?
        """, (complaint_id,)).fetchone()

    finally:
        conn.close()

    if complaint is None:
        return "Complaint not found", 404

    buffer = BytesIO()

    pdf = canvas.Canvas(buffer, pagesize=A4)

    width, height = A4

    # Black and gold header
    pdf.setFillColorRGB(0.05, 0.05, 0.05)
    pdf.rect(0, height - 120, width, 120, fill=1)

    pdf.setFillColorRGB(0.83, 0.68, 0.22)
    pdf.setFont("Helvetica-Bold", 21)

    pdf.drawString(
        50, height - 60,
        "CAMPUS MANAGEMENT SYSTEM"
    )

    pdf.setFont("Helvetica", 12)

    pdf.drawString(
        50, height - 85,
        "OFFICIAL COMPLAINT RECEIPT"
    )

    pdf.setFillColorRGB(0, 0, 0)
    pdf.setFont("Helvetica-Bold", 16)

    pdf.drawString(
        50, height - 165,
        "Complaint Details"
    )

    details = [
        ("Complaint ID", complaint["id"]),
        ("Student Name", complaint["student"]),
        ("USN", complaint["usn"]),
        ("Phone Number", complaint["phone"]),
        ("Department", complaint["department"]),
        ("Category", complaint["category"]),
        ("Location", complaint["location"]),
        ("Description", complaint["description"]),
        ("Registered Date", complaint["registered_date"]),
        (
            "Assigned Incharge",
            complaint["assigned_incharge"] or "Not assigned"
        ),
        (
            "Incharge Phone",
            complaint["incharge_phone"] or "Not available"
        ),
        ("Status", complaint["status"]),
        ("Solved Date", complaint["solved_date"] or "Not resolved")
    ]

    y = height - 205

    for label, value in details:

        pdf.setFont("Helvetica-Bold", 10)
        pdf.drawString(50, y, str(label) + ":")

        pdf.setFont("Helvetica", 10)

        lines = textwrap.wrap(
            str(value),
            width=65
        ) or [""]

        for line in lines:

            if y < 65:
                pdf.showPage()
                y = height - 60

            pdf.drawString(180, y, line)
            y -= 15

        y -= 10

    pdf.setFont("Helvetica-Oblique", 9)

    pdf.drawString(
        50, 40,
        "Thank you for using Campus Management System."
    )

    pdf.save()
    buffer.seek(0)

    return send_file(
        buffer,
        as_attachment=True,
        download_name=f"Complaint_Receipt_{complaint_id}.pdf",
        mimetype="application/pdf"
    )


# =====================================
# GENERATE PDF RESOLUTION REPORT
# =====================================

@app.route("/resolution-report")
def resolution_report():

    conn = get_db()

    try:

        complaints = conn.execute("""
            SELECT * FROM complaints
            WHERE status = 'Resolved'
            ORDER BY solved_date DESC
        """).fetchall()

    finally:
        conn.close()

    buffer = BytesIO()

    pdf = canvas.Canvas(buffer, pagesize=A4)

    width, height = A4

    pdf.setFillColorRGB(0.05, 0.05, 0.05)
    pdf.rect(0, height - 110, width, 110, fill=1)

    pdf.setFillColorRGB(0.83, 0.68, 0.22)
    pdf.setFont("Helvetica-Bold", 20)

    pdf.drawString(
        40, height - 55,
        "CAMPUS MANAGEMENT SYSTEM"
    )

    pdf.setFont("Helvetica", 12)

    pdf.drawString(
        40, height - 80,
        "COMPLAINT RESOLUTION REPORT"
    )

    y = height - 145

    pdf.setFillColorRGB(0, 0, 0)
    pdf.setFont("Helvetica-Bold", 10)

    pdf.drawString(40, y, "ID")
    pdf.drawString(75, y, "Student")
    pdf.drawString(185, y, "Category")
    pdf.drawString(290, y, "Registered")
    pdf.drawString(420, y, "Solved")

    y -= 20

    pdf.setFont("Helvetica", 8)

    for item in complaints:

        if y < 60:

            pdf.showPage()
            y = height - 60
            pdf.setFont("Helvetica", 8)

        pdf.drawString(40, y, str(item["id"]))
        pdf.drawString(75, y, item["student"][:18])
        pdf.drawString(185, y, item["category"][:18])
        pdf.drawString(290, y, item["registered_date"][:16])
        pdf.drawString(420, y, (item["solved_date"] or "")[:16])

        y -= 20

    if not complaints:

        pdf.drawString(
            40, y,
            "No resolved complaints available."
        )

    pdf.save()
    buffer.seek(0)

    return send_file(
        buffer,
        as_attachment=True,
        download_name="Resolution_Report.pdf",
        mimetype="application/pdf"
    )


# =====================================
# SUBMIT STUDENT FEEDBACK
# =====================================


@app.route("/api/feedback", methods=["POST"])
def submit_feedback():

    data = request.get_json(silent=True) or {}

    complaint_id = data.get("complaint_id")
    usn = data.get("usn")
    rating = data.get("rating")
    comments = data.get("comments")

    if not isinstance(usn, str) or not isinstance(comments, str):
        return jsonify({
            "success": False,
            "message": "Invalid feedback details."
        }), 400

    usn = usn.strip()
    comments = comments.strip()

    try:
        complaint_id = int(complaint_id)
        rating = int(rating)

        if complaint_id < 1 or rating < 1 or rating > 5:
            raise ValueError()

    except (ValueError, TypeError):
        return jsonify({
            "success": False,
            "message": "Invalid complaint ID or rating."
        }), 400

    if not usn or not comments:
        return jsonify({
            "success": False,
            "message": "Please fill all feedback details."
        }), 400

    conn = get_db()

    try:
        complaint = conn.execute("""
            SELECT * FROM complaints
            WHERE id = ? AND usn = ?
        """, (complaint_id, usn)).fetchone()

        if complaint is None:
            return jsonify({
                "success": False,
                "message": "Complaint ID and USN do not match."
            }), 404

        if complaint["status"] != "Resolved":
            return jsonify({
                "success": False,
                "message": "Feedback is available after resolution."
            }), 400

        conn.execute("""
            INSERT INTO feedback (
                complaint_id, usn, rating, comments, feedback_date
            )
            VALUES (?, ?, ?, ?, ?)
        """, (
            complaint_id,
            usn,
            rating,
            comments,
            datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        ))

        conn.commit()

        return jsonify({
            "success": True,
            "message": "Thank you! Feedback submitted successfully."
        })

    except sqlite3.IntegrityError:
        conn.rollback()
        return jsonify({
            "success": False,
            "message": "Feedback already submitted for this complaint."
        }), 400

    except sqlite3.Error as error:
        conn.rollback()
        print("Feedback database error:", error)
        return jsonify({
            "success": False,
            "message": "Unable to submit feedback."
        }), 500

    finally:
        conn.close()

    
    # =====================================
# START APPLICATION
# =====================================

if __name__ == "__main__":
    create_database()
    print("Database initialized successfully!")
    app.run(debug=True)
