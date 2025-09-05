import pandas as pd
from datetime import datetime, timedelta
from typing import List, Dict, Optional
import os
from config import BUSINESS_START_HOUR, BUSINESS_END_HOUR, BUSINESS_DAYS

class AppointmentScheduler:
    """Manages appointment scheduling and calendar operations."""
    
    def __init__(self, appointments_path: str = "data/appointments.csv"):
        self.appointments_path = appointments_path
        self._ensure_appointments_file_exists()
    
    def _ensure_appointments_file_exists(self):
        """Create appointments file if it doesn't exist."""
        if not os.path.exists(self.appointments_path):
            os.makedirs(os.path.dirname(self.appointments_path), exist_ok=True)
            # Create empty appointments file with headers
            columns = [
                'appointment_id', 'patient_id', 'doctor_id', 'appointment_date',
                'start_time', 'end_time', 'duration_minutes', 'status',
                'patient_name', 'doctor_name', 'location', 'appointment_type',
                'insurance_verified', 'forms_sent', 'reminder_count', 'created_at'
            ]
            df = pd.DataFrame(columns=columns)
            df.to_csv(self.appointments_path, index=False)
    
    def get_available_slots(self, doctor_id: str, date: datetime, duration_minutes: int) -> List[Dict]:
        """Get available appointment slots for a doctor on a specific date."""
        try:
            # Check if date is a business day
            if date.weekday() not in BUSINESS_DAYS:
                return []
            
            # Get existing appointments for the doctor on that date
            df = pd.read_csv(self.appointments_path)
            existing_appointments = df[
                (df['doctor_id'] == doctor_id) & 
                (df['appointment_date'] == date.strftime('%Y-%m-%d')) &
                (df['status'] != 'cancelled')
            ]
            
            # Generate time slots
            slots = []
            current_time = datetime.combine(date.date(), datetime.min.time().replace(hour=BUSINESS_START_HOUR))
            end_time = datetime.combine(date.date(), datetime.min.time().replace(hour=BUSINESS_END_HOUR))
            
            while current_time + timedelta(minutes=duration_minutes) <= end_time:
                slot_start = current_time.time()
                slot_end = (current_time + timedelta(minutes=duration_minutes)).time()
                
                # Check if slot conflicts with existing appointments
                is_available = True
                for _, apt in existing_appointments.iterrows():
                    apt_start = datetime.strptime(str(apt['start_time']), '%H:%M').time()
                    apt_end = datetime.strptime(str(apt['end_time']), '%H:%M').time()
                    
                    # Check for overlap
                    if not (slot_end <= apt_start or slot_start >= apt_end):
                        is_available = False
                        break
                
                if is_available:
                    slots.append({
                        'date': date.strftime('%Y-%m-%d'),
                        'start_time': slot_start.strftime('%H:%M'),
                        'end_time': slot_end.strftime('%H:%M'),
                        'duration': duration_minutes,
                        'display_time': f"{slot_start.strftime('%I:%M %p')} - {slot_end.strftime('%I:%M %p')}"
                    })
                
                current_time += timedelta(minutes=30)  # 30-minute intervals
            
            return slots
        except Exception as e:
            print(f"Error getting available slots: {e}")
            return []
    
    def book_appointment(self, appointment_data: Dict) -> str:
        """Book a new appointment."""
        try:
            df = pd.read_csv(self.appointments_path)
            
            # Generate appointment ID
            if df.empty:
                appointment_id = "APT001"
            else:
                max_id = df['appointment_id'].str.extract(r'APT(\d+)')[0].astype(int).max()
                appointment_id = f"APT{max_id + 1:03d}"
            
            # Prepare appointment record
            appointment_record = {
                'appointment_id': appointment_id,
                'patient_id': appointment_data.get('patient_id', ''),
                'doctor_id': appointment_data.get('doctor_id', ''),
                'appointment_date': appointment_data.get('appointment_date', ''),
                'start_time': appointment_data.get('start_time', ''),
                'end_time': appointment_data.get('end_time', ''),
                'duration_minutes': appointment_data.get('duration_minutes', 0),
                'status': 'confirmed',
                'patient_name': appointment_data.get('patient_name', ''),
                'doctor_name': appointment_data.get('doctor_name', ''),
                'location': appointment_data.get('location', ''),
                'appointment_type': 'New Patient' if appointment_data.get('is_new_patient', True) else 'Follow-up',
                'insurance_verified': False,
                'forms_sent': False,
                'reminder_count': 0,
                'created_at': datetime.now().isoformat()
            }
            
            # Add to dataframe
            new_row = pd.DataFrame([appointment_record])
            df = pd.concat([df, new_row], ignore_index=True)
            df.to_csv(self.appointments_path, index=False)
            
            return appointment_id
        except Exception as e:
            print(f"Error booking appointment: {e}")
            return ""
    
    def get_appointment(self, appointment_id: str) -> Optional[Dict]:
        """Get appointment by ID."""
        try:
            df = pd.read_csv(self.appointments_path)
            matches = df[df['appointment_id'] == appointment_id]
            if not matches.empty:
                return matches.iloc[0].to_dict()
            return None
        except Exception as e:
            print(f"Error getting appointment: {e}")
            return None
    
    def update_appointment_status(self, appointment_id: str, status: str, **kwargs):
        """Update appointment status and other fields."""
        try:
            df = pd.read_csv(self.appointments_path)
            mask = df['appointment_id'] == appointment_id
            
            df.loc[mask, 'status'] = status
            for key, value in kwargs.items():
                if key in df.columns:
                    df.loc[mask, key] = value
            
            df.to_csv(self.appointments_path, index=False)
        except Exception as e:
            print(f"Error updating appointment: {e}")
    
    def get_upcoming_appointments(self, days_ahead: int = 30) -> List[Dict]:
        """Get upcoming appointments for reminder processing."""
        try:
            df = pd.read_csv(self.appointments_path)
            
            # Filter for confirmed appointments in the next specified days
            today = datetime.now().date()
            future_date = today + timedelta(days=days_ahead)
            
            upcoming = df[
                (pd.to_datetime(df['appointment_date']).dt.date >= today) &
                (pd.to_datetime(df['appointment_date']).dt.date <= future_date) &
                (df['status'] == 'confirmed')
            ]
            
            return upcoming.to_dict(orient='records')
        except Exception as e:
            print(f"Error getting upcoming appointments: {e}")
            return []
    
    def get_next_available_dates(self, doctor_id: str, duration_minutes: int, num_days: int = 14) -> List[str]:
        """Get next available dates for a doctor."""
        available_dates = []
        current_date = datetime.now().date() + timedelta(days=1)  # Start from tomorrow
        
        days_checked = 0
        while len(available_dates) < 5 and days_checked < num_days:  # Show up to 5 dates
            if current_date.weekday() in BUSINESS_DAYS:
                slots = self.get_available_slots(doctor_id, datetime.combine(current_date, datetime.min.time()), duration_minutes)
                if slots:
                    available_dates.append(current_date.strftime('%Y-%m-%d'))
            
            current_date += timedelta(days=1)
            days_checked += 1
        
        return available_dates
