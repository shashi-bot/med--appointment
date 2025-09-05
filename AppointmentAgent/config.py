import os
from dotenv import load_dotenv

load_dotenv()

# API Keys and Configuration
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")
EMAIL_ADDRESS = os.getenv("EMAIL_ADDRESS")
EMAIL_PASSWORD = os.getenv("EMAIL_PASSWORD")

# Email Configuration
SMTP_SERVER = "smtp.gmail.com"
SMTP_PORT = 587

# Appointment Duration Settings (in minutes)
NEW_PATIENT_DURATION = 60
RETURNING_PATIENT_DURATION = 30

# Business Hours
BUSINESS_START_HOUR = 9
BUSINESS_END_HOUR = 17
BUSINESS_DAYS = [0, 1, 2, 3, 4]  # Monday to Friday

# Reminder Settings
REMINDER_DAYS = [7, 3, 1]  # Days before appointment to send reminders
