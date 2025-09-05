import os
from weasyprint import HTML, CSS
from typing import Dict, Optional
import tempfile

class FormGenerator:
    """Utility for generating PDF forms from HTML templates."""
    
    def __init__(self):
        self.form_template_path = "forms/patient_intake_form.html"
    
    def generate_intake_form_pdf(self, patient_info: Dict, output_path: Optional[str] = None) -> str:
        """Generate patient intake form PDF."""
        try:
            # Read HTML template
            with open(self.form_template_path, 'r', encoding='utf-8') as file:
                html_content = file.read()
            
            # Replace placeholders with patient information
            replacements = {
                '{{patient_name}}': f"{patient_info.get('first_name', '')} {patient_info.get('last_name', '')}",
                '{{appointment_date}}': patient_info.get('appointment_date', ''),
                '{{appointment_time}}': patient_info.get('display_time', ''),
                '{{doctor_name}}': patient_info.get('doctor_name', ''),
                '{{patient_dob}}': patient_info.get('date_of_birth', ''),
                '{{patient_phone}}': patient_info.get('phone', ''),
                '{{patient_email}}': patient_info.get('email', ''),
                '{{insurance_company}}': patient_info.get('insurance_company', ''),
                '{{member_id}}': patient_info.get('member_id', ''),
                '{{group_number}}': patient_info.get('group_number', '')
            }
            
            # Apply replacements
            for placeholder, value in replacements.items():
                html_content = html_content.replace(placeholder, str(value))
            
            # Generate output path if not provided
            if output_path is None:
                output_path = f"temp_intake_form_{patient_info.get('patient_id', 'unknown')}.pdf"
            
            # Generate PDF
            HTML(string=html_content).write_pdf(output_path)
            
            return output_path
            
        except Exception as e:
            print(f"Error generating intake form PDF: {e}")
            return ""
    
    def generate_appointment_summary_pdf(self, appointment_data: Dict, output_path: Optional[str] = None) -> str:
        """Generate appointment summary PDF."""
        try:
            # Create HTML content for appointment summary
            html_content = f"""
            <!DOCTYPE html>
            <html>
            <head>
                <meta charset="UTF-8">
                <title>Appointment Summary</title>
                <style>
                    body {{ font-family: Arial, sans-serif; margin: 40px; line-height: 1.6; }}
                    .header {{ text-align: center; border-bottom: 2px solid #333; padding-bottom: 20px; margin-bottom: 30px; }}
                    .clinic-name {{ font-size: 24px; font-weight: bold; color: #2c5aa0; }}
                    .section {{ margin: 20px 0; padding: 15px; border: 1px solid #ddd; border-radius: 5px; }}
                    .section-title {{ font-size: 18px; font-weight: bold; color: #333; margin-bottom: 10px; }}
                    .info-row {{ display: flex; margin: 8px 0; }}
                    .label {{ font-weight: bold; min-width: 150px; }}
                    .value {{ flex: 1; }}
                </style>
            </head>
            <body>
                <div class="header">
                    <div class="clinic-name">MediCare Allergy & Wellness Center</div>
                    <div>456 Healthcare Boulevard, Suite 300 | Phone: (555) 123-4567</div>
                    <h2>Appointment Summary</h2>
                </div>
                
                <div class="section">
                    <div class="section-title">Appointment Information</div>
                    <div class="info-row">
                        <div class="label">Appointment ID:</div>
                        <div class="value">{appointment_data.get('appointment_id', '')}</div>
                    </div>
                    <div class="info-row">
                        <div class="label">Patient Name:</div>
                        <div class="value">{appointment_data.get('first_name', '')} {appointment_data.get('last_name', '')}</div>
                    </div>
                    <div class="info-row">
                        <div class="label">Doctor:</div>
                        <div class="value">{appointment_data.get('doctor_name', '')}</div>
                    </div>
                    <div class="info-row">
                        <div class="label">Date:</div>
                        <div class="value">{appointment_data.get('appointment_date', '')}</div>
                    </div>
                    <div class="info-row">
                        <div class="label">Time:</div>
                        <div class="value">{appointment_data.get('display_time', '')}</div>
                    </div>
                    <div class="info-row">
                        <div class="label">Duration:</div>
                        <div class="value">{appointment_data.get('duration_minutes', '')} minutes</div>
                    </div>
                    <div class="info-row">
                        <div class="label">Location:</div>
                        <div class="value">{appointment_data.get('location', '')}</div>
                    </div>
                </div>
                
                <div class="section">
                    <div class="section-title">Patient Contact Information</div>
                    <div class="info-row">
                        <div class="label">Email:</div>
                        <div class="value">{appointment_data.get('email', '')}</div>
                    </div>
                    <div class="info-row">
                        <div class="label">Phone:</div>
                        <div class="value">{appointment_data.get('phone', '')}</div>
                    </div>
                    <div class="info-row">
                        <div class="label">Date of Birth:</div>
                        <div class="value">{appointment_data.get('date_of_birth', '')}</div>
                    </div>
                </div>
                
                <div class="section">
                    <div class="section-title">Insurance Information</div>
                    <div class="info-row">
                        <div class="label">Insurance Company:</div>
                        <div class="value">{appointment_data.get('insurance_company', '')}</div>
                    </div>
                    <div class="info-row">
                        <div class="label">Member ID:</div>
                        <div class="value">{appointment_data.get('member_id', '')}</div>
                    </div>
                    <div class="info-row">
                        <div class="label">Group Number:</div>
                        <div class="value">{appointment_data.get('group_number', 'Not provided')}</div>
                    </div>
                </div>
                
                <div class="section">
                    <div class="section-title">Important Reminders</div>
                    <ul>
                        <li>Arrive 15 minutes early for check-in</li>
                        <li>Bring your insurance card and photo ID</li>
                        <li>Complete your intake forms before arrival</li>
                        <li>If allergy testing is planned, stop antihistamines 7 days before your visit</li>
                    </ul>
                </div>
                
                <div style="text-align: center; margin-top: 40px; color: #666;">
                    <p>Generated on: {appointment_data.get('created_at', '')}</p>
                    <p>For questions or changes, please call (555) 123-4567</p>
                </div>
            </body>
            </html>
            """
            
            # Generate output path if not provided
            if output_path is None:
                output_path = f"appointment_summary_{appointment_data.get('appointment_id', 'unknown')}.pdf"
            
            # Generate PDF
            HTML(string=html_content).write_pdf(output_path)
            
            return output_path
            
        except Exception as e:
            print(f"Error generating appointment summary PDF: {e}")
            return ""
    
    def create_temp_pdf(self, html_content: str, filename_prefix: str = "temp_form") -> str:
        """Create a temporary PDF file from HTML content."""
        try:
            # Create temporary file
            temp_file = tempfile.NamedTemporaryFile(
                delete=False, 
                suffix='.pdf', 
                prefix=filename_prefix
            )
            temp_path = temp_file.name
            temp_file.close()
            
            # Generate PDF
            HTML(string=html_content).write_pdf(temp_path)
            
            return temp_path
            
        except Exception as e:
            print(f"Error creating temporary PDF: {e}")
            return ""
    
    def cleanup_temp_file(self, file_path: str):
        """Clean up temporary file."""
        try:
            if os.path.exists(file_path):
                os.remove(file_path)
        except Exception as e:
            print(f"Error cleaning up temporary file: {e}")
