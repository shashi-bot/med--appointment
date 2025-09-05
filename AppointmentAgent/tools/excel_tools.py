import pandas as pd
from datetime import datetime
from typing import Dict, List, Optional
import os

class ExcelExporter:
    """Handles Excel export operations for appointments and reports."""
    
    def export_appointment_summary(self, appointment_data: Dict, filename: Optional[str] = None) -> str:
        """Export single appointment to Excel."""
        try:
            if filename is None:
                timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
                filename = f"appointment_summary_{timestamp}.xlsx"
            
            # Prepare data for export
            export_data = {
                'Appointment Information': [
                    {'Field': 'Appointment ID', 'Value': appointment_data.get('appointment_id', '')},
                    {'Field': 'Patient Name', 'Value': appointment_data.get('patient_name', '')},
                    {'Field': 'Doctor', 'Value': appointment_data.get('doctor_name', '')},
                    {'Field': 'Date', 'Value': appointment_data.get('appointment_date', '')},
                    {'Field': 'Time', 'Value': appointment_data.get('display_time', '')},
                    {'Field': 'Duration', 'Value': f"{appointment_data.get('duration_minutes', '')} minutes"},
                    {'Field': 'Location', 'Value': appointment_data.get('location', '')},
                    {'Field': 'Type', 'Value': appointment_data.get('appointment_type', '')},
                    {'Field': 'Status', 'Value': appointment_data.get('status', '')},
                    {'Field': 'Created', 'Value': appointment_data.get('created_at', '')}
                ],
                'Patient Details': [
                    {'Field': 'Patient ID', 'Value': appointment_data.get('patient_id', '')},
                    {'Field': 'Email', 'Value': appointment_data.get('patient_email', '')},
                    {'Field': 'Phone', 'Value': appointment_data.get('patient_phone', '')},
                    {'Field': 'Date of Birth', 'Value': appointment_data.get('date_of_birth', '')},
                    {'Field': 'Address', 'Value': appointment_data.get('patient_address', '')},
                    {'Field': 'Emergency Contact', 'Value': appointment_data.get('emergency_contact', '')},
                    {'Field': 'Emergency Phone', 'Value': appointment_data.get('emergency_phone', '')}
                ],
                'Insurance Information': [
                    {'Field': 'Insurance Company', 'Value': appointment_data.get('insurance_company', '')},
                    {'Field': 'Member ID', 'Value': appointment_data.get('member_id', '')},
                    {'Field': 'Group Number', 'Value': appointment_data.get('group_number', '')},
                    {'Field': 'Verified', 'Value': 'Yes' if appointment_data.get('insurance_verified', False) else 'No'}
                ],
                'Forms and Communication': [
                    {'Field': 'Forms Sent', 'Value': 'Yes' if appointment_data.get('forms_sent', False) else 'No'},
                    {'Field': 'Reminders Sent', 'Value': appointment_data.get('reminder_count', 0)},
                    {'Field': 'Last Reminder', 'Value': appointment_data.get('last_reminder_date', 'N/A')}
                ]
            }
            
            # Create Excel file with multiple sheets
            with pd.ExcelWriter(filename, engine='openpyxl') as writer:
                for sheet_name, data in export_data.items():
                    df = pd.DataFrame(data)
                    df.to_excel(writer, sheet_name=sheet_name, index=False)
                    
                    # Auto-adjust column widths
                    worksheet = writer.sheets[sheet_name]
                    for column in worksheet.columns:
                        max_length = 0
                        column_letter = column[0].column_letter
                        for cell in column:
                            try:
                                if len(str(cell.value)) > max_length:
                                    max_length = len(str(cell.value))
                            except:
                                pass
                        adjusted_width = min(max_length + 2, 50)
                        worksheet.column_dimensions[column_letter].width = adjusted_width
            
            return filename
        except Exception as e:
            print(f"Error exporting appointment to Excel: {e}")
            return ""
    
    def export_daily_appointments(self, date: str, appointments: List[Dict], filename: Optional[str] = None) -> str:
        """Export daily appointment report."""
        try:
            if filename is None:
                filename = f"daily_appointments_{date.replace('-', '')}.xlsx"
            
            # Prepare daily summary
            summary_data = []
            for apt in appointments:
                summary_data.append({
                    'Appointment ID': apt.get('appointment_id', ''),
                    'Time': apt.get('display_time', ''),
                    'Patient Name': apt.get('patient_name', ''),
                    'Doctor': apt.get('doctor_name', ''),
                    'Type': apt.get('appointment_type', ''),
                    'Duration': f"{apt.get('duration_minutes', '')} min",
                    'Status': apt.get('status', ''),
                    'Insurance': apt.get('insurance_company', ''),
                    'Forms Sent': 'Yes' if apt.get('forms_sent', False) else 'No',
                    'Contact': apt.get('patient_phone', '')
                })
            
            # Create statistics
            total_appointments = len(appointments)
            new_patients = len([apt for apt in appointments if apt.get('appointment_type') == 'New Patient'])
            returning_patients = total_appointments - new_patients
            total_duration = sum([apt.get('duration_minutes', 0) for apt in appointments])
            
            stats_data = [
                {'Metric': 'Total Appointments', 'Value': total_appointments},
                {'Metric': 'New Patients', 'Value': new_patients},
                {'Metric': 'Returning Patients', 'Value': returning_patients},
                {'Metric': 'Total Duration (minutes)', 'Value': total_duration},
                {'Metric': 'Average Duration (minutes)', 'Value': total_duration / total_appointments if total_appointments > 0 else 0},
                {'Metric': 'Report Generated', 'Value': datetime.now().strftime('%Y-%m-%d %H:%M:%S')}
            ]
            
            # Create Excel file
            with pd.ExcelWriter(filename, engine='openpyxl') as writer:
                # Summary sheet
                df_summary = pd.DataFrame(summary_data)
                df_summary.to_excel(writer, sheet_name='Appointments', index=False)
                
                # Statistics sheet
                df_stats = pd.DataFrame(stats_data)
                df_stats.to_excel(writer, sheet_name='Statistics', index=False)
                
                # Auto-adjust column widths for both sheets
                for sheet_name in writer.sheets:
                    worksheet = writer.sheets[sheet_name]
                    for column in worksheet.columns:
                        max_length = 0
                        column_letter = column[0].column_letter
                        for cell in column:
                            try:
                                if len(str(cell.value)) > max_length:
                                    max_length = len(str(cell.value))
                            except:
                                pass
                        adjusted_width = min(max_length + 2, 50)
                        worksheet.column_dimensions[column_letter].width = adjusted_width
            
            return filename
        except Exception as e:
            print(f"Error exporting daily appointments: {e}")
            return ""
    
    def export_admin_report(self, appointments: List[Dict], filename: Optional[str] = None) -> str:
        """Export comprehensive admin report."""
        try:
            if filename is None:
                timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
                filename = f"admin_report_{timestamp}.xlsx"
            
            # Prepare comprehensive data
            detailed_data = []
            for apt in appointments:
                detailed_data.append({
                    'Appointment ID': apt.get('appointment_id', ''),
                    'Date': apt.get('appointment_date', ''),
                    'Time': apt.get('start_time', ''),
                    'Patient ID': apt.get('patient_id', ''),
                    'Patient Name': apt.get('patient_name', ''),
                    'Email': apt.get('patient_email', ''),
                    'Phone': apt.get('patient_phone', ''),
                    'Doctor': apt.get('doctor_name', ''),
                    'Location': apt.get('location', ''),
                    'Type': apt.get('appointment_type', ''),
                    'Duration': apt.get('duration_minutes', ''),
                    'Status': apt.get('status', ''),
                    'Insurance Company': apt.get('insurance_company', ''),
                    'Member ID': apt.get('member_id', ''),
                    'Insurance Verified': apt.get('insurance_verified', ''),
                    'Forms Sent': apt.get('forms_sent', ''),
                    'Reminder Count': apt.get('reminder_count', ''),
                    'Created Date': apt.get('created_at', '')
                })
            
            # Generate analytics
            status_counts = {}
            insurance_companies = {}
            appointment_types = {}
            
            for apt in appointments:
                # Status counts
                status = apt.get('status', 'Unknown')
                status_counts[status] = status_counts.get(status, 0) + 1
                
                # Insurance companies
                insurance = apt.get('insurance_company', 'Unknown')
                insurance_companies[insurance] = insurance_companies.get(insurance, 0) + 1
                
                # Appointment types
                apt_type = apt.get('appointment_type', 'Unknown')
                appointment_types[apt_type] = appointment_types.get(apt_type, 0) + 1
            
            # Create analytics data
            analytics_data = []
            analytics_data.append({'Category': 'STATUS BREAKDOWN', 'Item': '', 'Count': ''})
            for status, count in status_counts.items():
                analytics_data.append({'Category': 'Status', 'Item': status, 'Count': count})
            
            analytics_data.append({'Category': '', 'Item': '', 'Count': ''})
            analytics_data.append({'Category': 'INSURANCE COMPANIES', 'Item': '', 'Count': ''})
            for insurance, count in insurance_companies.items():
                analytics_data.append({'Category': 'Insurance', 'Item': insurance, 'Count': count})
            
            analytics_data.append({'Category': '', 'Item': '', 'Count': ''})
            analytics_data.append({'Category': 'APPOINTMENT TYPES', 'Item': '', 'Count': ''})
            for apt_type, count in appointment_types.items():
                analytics_data.append({'Category': 'Type', 'Item': apt_type, 'Count': count})
            
            # Create Excel file
            with pd.ExcelWriter(filename, engine='openpyxl') as writer:
                # Detailed appointments sheet
                df_detailed = pd.DataFrame(detailed_data)
                df_detailed.to_excel(writer, sheet_name='All Appointments', index=False)
                
                # Analytics sheet
                df_analytics = pd.DataFrame(analytics_data)
                df_analytics.to_excel(writer, sheet_name='Analytics', index=False)
                
                # Auto-adjust column widths
                for sheet_name in writer.sheets:
                    worksheet = writer.sheets[sheet_name]
                    for column in worksheet.columns:
                        max_length = 0
                        column_letter = column[0].column_letter
                        for cell in column:
                            try:
                                if len(str(cell.value)) > max_length:
                                    max_length = len(str(cell.value))
                            except:
                                pass
                        adjusted_width = min(max_length + 2, 50)
                        worksheet.column_dimensions[column_letter].width = adjusted_width
            
            return filename
        except Exception as e:
            print(f"Error exporting admin report: {e}")
            return ""
