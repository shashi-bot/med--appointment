import pandas as pd
import csv
from typing import Optional, Dict, List
from datetime import datetime, timedelta
import random
import os

class PatientDatabase:
    """Manages patient database operations."""
    
    def __init__(self, csv_path: str = "data/patients.csv"):
        self.csv_path = csv_path
        self._ensure_database_exists()
    
    def _ensure_database_exists(self):
        """Create patient database if it doesn't exist."""
        if not os.path.exists(self.csv_path):
            os.makedirs(os.path.dirname(self.csv_path), exist_ok=True)
            self._generate_synthetic_patients()
    
    def _generate_synthetic_patients(self):
        """Generate 50 synthetic patients for the database."""
        first_names = [
            "James", "Mary", "John", "Patricia", "Robert", "Jennifer", "Michael", "Linda",
            "William", "Elizabeth", "David", "Barbara", "Richard", "Susan", "Joseph", "Jessica",
            "Thomas", "Sarah", "Christopher", "Karen", "Charles", "Nancy", "Daniel", "Lisa",
            "Matthew", "Betty", "Anthony", "Helen", "Mark", "Sandra", "Donald", "Donna",
            "Steven", "Carol", "Paul", "Ruth", "Andrew", "Sharon", "Joshua", "Michelle",
            "Kenneth", "Laura", "Kevin", "Sarah", "Brian", "Kimberly", "George", "Deborah",
            "Timothy", "Dorothy"
        ]
        
        last_names = [
            "Smith", "Johnson", "Williams", "Brown", "Jones", "Garcia", "Miller", "Davis",
            "Rodriguez", "Martinez", "Hernandez", "Lopez", "Gonzalez", "Wilson", "Anderson", "Thomas",
            "Taylor", "Moore", "Jackson", "Martin", "Lee", "Perez", "Thompson", "White",
            "Harris", "Sanchez", "Clark", "Ramirez", "Lewis", "Robinson", "Walker", "Young",
            "Allen", "King", "Wright", "Scott", "Torres", "Nguyen", "Hill", "Flores",
            "Green", "Adams", "Nelson", "Baker", "Hall", "Rivera", "Campbell", "Mitchell",
            "Carter", "Roberts"
        ]
        
        patients = []
        for i in range(50):
            # Generate birth date (ages 18-80)
            age = random.randint(18, 80)
            birth_date = datetime.now() - timedelta(days=age*365 + random.randint(0, 365))
            
            patient = {
                'patient_id': f"P{i+1:03d}",
                'first_name': random.choice(first_names),
                'last_name': random.choice(last_names),
                'date_of_birth': birth_date.strftime("%m/%d/%Y"),
                'email': f"patient{i+1}@email.com",
                'phone': f"({random.randint(200,999)}) {random.randint(200,999)}-{random.randint(1000,9999)}",
                'address': f"{random.randint(100,9999)} {random.choice(['Main', 'Oak', 'First', 'Second', 'Park', 'Washington'])} St",
                'city': random.choice(['Springfield', 'Franklin', 'Georgetown', 'Clinton', 'Madison', 'Salem']),
                'state': random.choice(['CA', 'TX', 'FL', 'NY', 'PA', 'IL', 'OH', 'GA', 'NC', 'MI']),
                'zip_code': f"{random.randint(10000,99999)}",
                'emergency_contact': f"{random.choice(first_names)} {random.choice(last_names)}",
                'emergency_phone': f"({random.randint(200,999)}) {random.randint(200,999)}-{random.randint(1000,9999)}",
                'insurance_company': random.choice(['Blue Cross Blue Shield', 'Aetna', 'Cigna', 'UnitedHealth', 'Humana']),
                'member_id': f"{random.choice(['ABC', 'XYZ', 'DEF'])}{random.randint(100000,999999)}",
                'group_number': f"GRP{random.randint(1000,9999)}",
                'last_visit': (datetime.now() - timedelta(days=random.randint(30, 730))).strftime("%m/%d/%Y") if random.random() > 0.3 else "",
                'allergies': random.choice(['None', 'Penicillin', 'Peanuts', 'Shellfish', 'Latex', 'Dust mites', '']),
                'notes': random.choice(['', 'Requires wheelchair access', 'Prefers morning appointments', 'Anxious patient'])
            }
            patients.append(patient)
        
        # Save to CSV
        df = pd.DataFrame(patients)
        df.to_csv(self.csv_path, index=False)
    
    def lookup_patient(self, first_name: str, last_name: str, date_of_birth: str) -> Optional[Dict]:
        """Look up patient by name and date of birth."""
        try:
            df = pd.read_csv(self.csv_path)
            matches = df[
                (df['first_name'].str.lower() == first_name.lower()) & 
                (df['last_name'].str.lower() == last_name.lower()) & 
                (df['date_of_birth'] == date_of_birth)
            ]
            
            if not matches.empty:
                patient = matches.iloc[0].to_dict()
                patient['is_returning'] = bool(patient.get('last_visit', ''))
                return patient
            return None
        except Exception as e:
            print(f"Error looking up patient: {e}")
            return None
    
    def search_patients(self, query: str) -> List[Dict]:
        """Search patients by name or ID."""
        try:
            df = pd.read_csv(self.csv_path)
            query_lower = query.lower()
            
            matches = df[
                df['first_name'].str.lower().str.contains(query_lower, na=False) |
                df['last_name'].str.lower().str.contains(query_lower, na=False) |
                df['patient_id'].str.lower().str.contains(query_lower, na=False)
            ]
            
            return matches.to_dict(orient='records')
        except Exception as e:
            print(f"Error searching patients: {e}")
            return []
    
    def add_patient(self, patient_data: Dict) -> str:
        """Add new patient to database."""
        try:
            df = pd.read_csv(self.csv_path)
            
            # Generate new patient ID
            max_id = df['patient_id'].str.extract(r'P(\d+)')[0].astype(int).max()
            new_id = f"P{max_id + 1:03d}"
            
            patient_data['patient_id'] = new_id
            patient_data['last_visit'] = ""
            patient_data['is_returning'] = False
            
            # Add to dataframe
            new_row = pd.DataFrame([patient_data])
            df = pd.concat([df, new_row], ignore_index=True)
            df.to_csv(self.csv_path, index=False)
            
            return new_id
        except Exception as e:
            print(f"Error adding patient: {e}")
            return ""
    
    def update_last_visit(self, patient_id: str, visit_date: str = None):
        """Update patient's last visit date."""
        try:
            df = pd.read_csv(self.csv_path)
            if visit_date is None:
                visit_date = datetime.now().strftime("%m/%d/%Y")
            
            df.loc[df['patient_id'] == patient_id, 'last_visit'] = visit_date
            df.to_csv(self.csv_path, index=False)
        except Exception as e:
            print(f"Error updating last visit: {e}")

class DoctorDatabase:
    """Manages doctor database operations."""
    
    def __init__(self, csv_path: str = "data/doctors.csv"):
        self.csv_path = csv_path
        self._ensure_database_exists()
    
    def _ensure_database_exists(self):
        """Create doctor database if it doesn't exist."""
        if not os.path.exists(self.csv_path):
            os.makedirs(os.path.dirname(self.csv_path), exist_ok=True)
            self._generate_doctor_data()
    
    def _generate_doctor_data(self):
        """Generate synthetic doctor data."""
        doctors = [
            {
                'doctor_id': 'D001',
                'name': 'Dr. Sarah Johnson',
                'specialty': 'Allergy & Immunology',
                'location': 'Main Office',
                'email': 'sjohnson@medicareallergy.com',
                'working_days': 'Monday,Tuesday,Wednesday,Thursday,Friday',
                'start_time': '09:00',
                'end_time': '17:00'
            },
            {
                'doctor_id': 'D002',
                'name': 'Dr. Michael Chen',
                'specialty': 'Allergy & Immunology',
                'location': 'Main Office',
                'email': 'mchen@medicareallergy.com',
                'working_days': 'Monday,Tuesday,Wednesday,Thursday,Friday',
                'start_time': '08:00',
                'end_time': '16:00'
            },
            {
                'doctor_id': 'D003',
                'name': 'Dr. Emily Rodriguez',
                'specialty': 'Pulmonology',
                'location': 'Wellness Center',
                'email': 'erodriguez@medicareallergy.com',
                'working_days': 'Tuesday,Wednesday,Thursday,Friday',
                'start_time': '10:00',
                'end_time': '18:00'
            }
        ]
        
        df = pd.DataFrame(doctors)
        df.to_csv(self.csv_path, index=False)
    
    def get_doctors(self) -> List[Dict]:
        """Get all doctors."""
        try:
            df = pd.read_csv(self.csv_path)
            return df.to_dict('records')
        except Exception as e:
            print(f"Error getting doctors: {e}")
            return []
    
    def get_doctor_by_name(self, name: str) -> Optional[Dict]:
        """Get doctor by name."""
        try:
            df = pd.read_csv(self.csv_path)
            matches = df[df['name'].str.lower().str.contains(name.lower(), na=False)]
            if not matches.empty:
                return matches.iloc[0].to_dict()
            return None
        except Exception as e:
            print(f"Error getting doctor: {e}")
            return None
    
    def get_locations(self) -> List[str]:
        """Get all available locations."""
        try:
            df = pd.read_csv(self.csv_path)
            return df['location'].unique().tolist()
        except Exception as e:
            print(f"Error getting locations: {e}")
            return []
