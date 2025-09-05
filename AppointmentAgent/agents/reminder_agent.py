from langchain_google_genai import ChatGoogleGenerativeAI
from tools.calendar_tools import AppointmentScheduler
from tools.email_tools import EmailService
from datetime import datetime, timedelta
from typing import Dict, List
import os

class ReminderAgent:
    """Agent responsible for managing appointment reminders."""
    
    def __init__(self):
        self.llm = ChatGoogleGenerativeAI(
            model="gemini-2.5-flash",
            google_api_key=os.getenv("GEMINI_API_KEY")
        )
        self.scheduler = AppointmentScheduler()
        self.email_service = EmailService()
    
    def process_reminders(self) -> Dict:
        """Process all due reminders."""
        try:
            # Get upcoming appointments
            upcoming_appointments = self.scheduler.get_upcoming_appointments()
            
            if not upcoming_appointments:
                return {
                    'status': 'success',
                    'message': 'No upcoming appointments require reminders',
                    'reminders_sent': 0
                }
            
            # Send reminders
            results = self.email_service.process_reminders(upcoming_appointments)
            
            return {
                'status': 'success',
                'message': f"Processed {len(upcoming_appointments)} appointments",
                'reminders_sent': results['sent'],
                'failed': results['failed'],
                'skipped': results['skipped']
            }
            
        except Exception as e:
            return {
                'status': 'error',
                'message': f"Error processing reminders: {str(e)}",
                'reminders_sent': 0
            }
    
    def send_individual_reminder(self, appointment_id: str, reminder_type: int) -> bool:
        """Send individual reminder for specific appointment."""
        try:
            appointment = self.scheduler.get_appointment(appointment_id)
            if not appointment:
                return False
            
            patient_email = appointment.get('patient_email', '')
            if not patient_email:
                return False
            
            success = self.email_service.send_reminder_email(
                patient_email, 
                appointment, 
                reminder_type
            )
            
            if success:
                # Update reminder count
                self.scheduler.update_appointment_status(
                    appointment_id,
                    appointment['status'],
                    reminder_count=reminder_type,
                    last_reminder_date=datetime.now().isoformat()
                )
            
            return success
            
        except Exception as e:
            print(f"Error sending individual reminder: {e}")
            return False
    
    def generate_reminder_report(self) -> str:
        """Generate report of reminder activities."""
        try:
            upcoming_appointments = self.scheduler.get_upcoming_appointments()
            
            if not upcoming_appointments:
                return "No upcoming appointments require attention."
            
            report_lines = ["📧 **Appointment Reminder Status Report**", ""]
            
            today = datetime.now().date()
            reminder_due = {
                7: [],  # 7 days before
                3: [],  # 3 days before  
                1: []   # 1 day before
            }
            
            for appointment in upcoming_appointments:
                apt_date = datetime.strptime(appointment['appointment_date'], '%Y-%m-%d').date()
                days_until = (apt_date - today).days
                
                if days_until in [7, 3, 1]:
                    reminder_due[days_until].append(appointment)
            
            for days, appointments in reminder_due.items():
                if appointments:
                    report_lines.append(f"**{days} Day{'s' if days > 1 else ''} Before Reminders Due:** {len(appointments)} appointments")
                    for apt in appointments:
                        status = "✅ Sent" if apt.get('reminder_count', 0) >= (4 - days) else "⏳ Pending"
                        report_lines.append(f"  - {apt['patient_name']} ({apt['appointment_date']} {apt['start_time']}) - {status}")
                    report_lines.append("")
            
            return "\n".join(report_lines)
            
        except Exception as e:
            return f"Error generating reminder report: {str(e)}"
