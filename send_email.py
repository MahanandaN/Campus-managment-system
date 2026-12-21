import smtplib
import os
import ssl
from email.mime.text import MIMEText
from dotenv import load_dotenv

from incharge_emails import DOMAIN_INCHARGE_EMAILS
load_dotenv()


def send_complaint_email(receiver_email, complaint_id,
                         student, department, category,
                         location, description):

    sender_email = os.getenv("SENDER_EMAIL")
    receiver_email = receiver_email or DOMAIN_INCHARGE_EMAILS.get(category)
    app_password = os.getenv("APP_PASSWORD")

    if not sender_email or not app_password:
        print("Email configuration missing in .env")
        return False

    if not receiver_email:
        print("Incharge email address missing")
        return False

    subject = f"New Complaint Registered - #{complaint_id}"

    message = f"""
Hello,

A new complaint has been registered.

Complaint ID: {complaint_id}
Student: {student}
Department: {department}
Category: {category}
Location: {location}
Description: {description}

Please take necessary action.

Regards,
Campus Management System
"""

    msg = MIMEText(message)
    msg["Subject"] = subject
    msg["From"] = sender_email
    msg["To"] = receiver_email

    try:
        with smtplib.SMTP_SSL(
            "smtp.gmail.com", 465, timeout=30,context=ssl.create_default_context()
        ) as server:

            print("STEP 1: SMTP connected")

            server.login(sender_email, app_password)

            print("STEP 2: Gmail login successful")

            server.send_message(msg)

            print("STEP 3: Email sent successfully")

        return True

    except Exception as e:
        print("EMAIL ERROR:", repr(e))
        return False