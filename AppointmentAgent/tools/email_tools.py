import smtplib
import os
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from email.mime.base import MIMEBase
from email import encoders
from datetime import datetime, timedelta
from typing import Dict, List, Optional
import weasyprint
from config import EMAIL_ADDRESS, EMAIL_PASSWORD, SMTP_SERVER, SMTP_PORT

class EmailService:
    """Handles email operations including sending confirmations and reminders."""
    
    def __init__(self):
        self.email_address = EMAIL_ADDRESS
        self.email_password = EMAIL_PASSWORD
        self.smtp_server = SMTP_SERVER
        self.smtp_port = SMTP_PORT
    
    def _create_smtp_connection(self):
        """Create SMTP connection."""
        try:
            server = smtplib.SMTP(self.smtp_server, self.smtp_port)
            server.starttls()
            server.login(self.email_address, self.email_password)
            return server
        except Exception as e:
            print(f"Error creating SMTP connection: {e}")
            return None
    
    def _get_intake_form_pdf(self) -> str:
        """Get the existing PDF intake form."""
        pdf_path = "forms/patient_intake_form.pdf"
        if os.path.exists(pdf_path):
            return pdf_path
        else:
            print("Intake form PDF not found")
            return ""
    
    def send_appointment_confirmation(self, patient_email: str, appointment_data: Dict) -> bool:
        """Send appointment confirmation email with intake form."""
        try:
            server = self._create_smtp_connection()
            if not server:
                return False
            
            # Create message
            msg = MIMEMultipart()
            msg['From'] = self.email_address
            msg['To'] = patient_email
            msg['Subject'] = "Appointment Confirmation - MediCare Allergy & Wellness Center"
            
            # Email body
            body = f"""
            Dear {appointment_data.get('patient_name', '')},
            
            Your appointment has been confirmed with the following details:
            
            Doctor: {appointment_data.get('doctor_name', '')}
            Date: {appointment_data.get('appointment_date', '')}
            Time: {appointment_data.get('display_time', '')}
            Location: {appointment_data.get('location', '')}
            Duration: {appointment_data.get('duration_minutes', '')} minutes
            Appointment ID: {appointment_data.get('appointment_id', '')}
            
            IMPORTANT INSTRUCTIONS:
            - Please complete the attached intake form and bring it to your appointment
            - Arrive 15 minutes early for check-in
            - Bring your insurance card and photo ID
            - If allergy testing is planned, stop antihistamines 7 days before your visit
            
            If you need to reschedule or cancel, please call us at (555) 123-4567.
            
            Thank you for choosing MediCare Allergy & Wellness Center.
            
            Best regards,
            MediCare Allergy & Wellness Center
            456 Healthcare Boulevard, Suite 300
            Phone: (555) 123-4567
            """
            
            msg.attach(MIMEText(body, 'plain'))
            
            # Attach the existing PDF intake form
            pdf_path = self._get_intake_form_pdf()
            if pdf_path and os.path.exists(pdf_path):
                with open(pdf_path, "rb") as attachment:
                    part = MIMEBase('application', 'octet-stream')
                    part.set_payload(attachment.read())
                
                encoders.encode_base64(part)
                part.add_header(
                    'Content-Disposition',
                    f'attachment; filename= "Patient_Intake_Form.pdf"'
                )
                msg.attach(part)
            
            # Send email
            server.send_message(msg)
            server.quit()
            
            return True
        except Exception as e:
            print(f"Error sending confirmation email: {e}")
            return False
    
    def send_reminder_email(self, patient_email: str, appointment_data: Dict, reminder_type: int) -> bool:
        """Send appointment reminder email."""
        try:
            server = self._create_smtp_connection()
            if not server:
                return False
            
            # Create message
            msg = MIMEMultipart()
            msg['From'] = self.email_address
            msg['To'] = patient_email
            
            if reminder_type == 1:  # 7 days before
                msg['Subject'] = "Appointment Reminder - 1 Week - MediCare Allergy & Wellness Center"
                body = f"""
                Dear {appointment_data.get('patient_name', '')},
                
                This is a friendly reminder about your upcoming appointment:
                
                Doctor: {appointment_data.get('doctor_name', '')}
                Date: {appointment_data.get('appointment_date', '')}
                Time: {appointment_data.get('display_time', '')}
                Location: {appointment_data.get('location', '')}
                Appointment ID: {appointment_data.get('appointment_id', '')}
                
                IMPORTANT REMINDERS:
                - Complete your intake forms if you haven't already
                - If allergy testing is planned, stop antihistamines NOW (7 days before)
                - Confirm your attendance by calling (555) 123-4567
                
                Looking forward to seeing you!
                
                Best regards,
                MediCare Allergy & Wellness Center
                """
                
            elif reminder_type == 2:  # 3 days before
                msg['Subject'] = "Appointment Reminder - 3 Days - Action Required"
                body = f"""
                Dear {appointment_data.get('patient_name', '')},
                
                Your appointment is in 3 days. Please confirm the following:
                
                APPOINTMENT DETAILS:
                Doctor: {appointment_data.get('doctor_name', '')}
                Date: {appointment_data.get('appointment_date', '')}
                Time: {appointment_data.get('display_time', '')}
                Location: {appointment_data.get('location', '')}
                
                ACTION REQUIRED - Please reply to this email with:
                1. Have you completed your intake forms? (Yes/No)
                2. Will you attend this appointment? (Yes/No/Need to reschedule)
                3. If rescheduling, please provide reason
                
                REMINDERS:
                - Stop antihistamines if not already done
                - Bring insurance card and photo ID
                
                Please reply within 24 hours to confirm.
                
                Best regards,
                MediCare Allergy & Wellness Center
                """
                
            else:  # 1 day before
                msg['Subject'] = "Appointment Tomorrow - Final Confirmation Required"
                body = f"""
                Dear {appointment_data.get('patient_name', '')},
                
                Your appointment is TOMORROW. Final confirmation needed:
                
                APPOINTMENT DETAILS:
                Doctor: {appointment_data.get('doctor_name', '')}
                Date: {appointment_data.get('appointment_date', '')}
                Time: {appointment_data.get('display_time', '')}
                Location: {appointment_data.get('location', '')}
                
                URGENT - Please reply ASAP:
                1. Have you completed your intake forms? (Yes/No)
                2. Will you attend tomorrow's appointment? (Yes/No)
                3. If canceling, please provide reason
                
                FINAL REMINDERS:
                - Arrive 15 minutes early
                - Bring insurance card and photo ID
                - No antihistamines should have been taken for 7 days
                
                Please confirm by calling (555) 123-4567 or replying to this email.
                
                Best regards,
                MediCare Allergy & Wellness Center
                """
            
            msg.attach(MIMEText(body, 'plain'))
            
            # Send email
            server.send_message(msg)
            server.quit()
            
            return True
        except Exception as e:
            print(f"Error sending reminder email: {e}")
            return False
    
    def process_reminders(self, appointments: List[Dict]) -> Dict:
        """Process and send reminders for upcoming appointments."""
        from config import REMINDER_DAYS
        
        results = {
            'sent': 0,
            'failed': 0,
            'skipped': 0
        }
        
        today = datetime.now().date()
        
        for appointment in appointments:
            try:
                apt_date = datetime.strptime(appointment['appointment_date'], '%Y-%m-%d').date()
                days_until = (apt_date - today).days
                
                reminder_type = None
                if days_until == REMINDER_DAYS[0]:  # 7 days
                    reminder_type = 1
                elif days_until == REMINDER_DAYS[1]:  # 3 days
                    reminder_type = 2
                elif days_until == REMINDER_DAYS[2]:  # 1 day
                    reminder_type = 3
                
                if reminder_type:
                    # Check if this reminder was already sent
                    current_reminders = appointment.get('reminder_count', 0)
                    if current_reminders < reminder_type:
                        # Send reminder
                        patient_email = appointment.get('patient_email', '')
                        if patient_email and self.send_reminder_email(patient_email, appointment, reminder_type):
                            results['sent'] += 1
                            # Update reminder count (this would need to be done in the database)
                        else:
                            results['failed'] += 1
                    else:
                        results['skipped'] += 1
                
            except Exception as e:
                print(f"Error processing reminder for appointment {appointment.get('appointment_id', '')}: {e}")
                results['failed'] += 1
        
        return results
