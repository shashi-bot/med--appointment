import os
import re
from typing import Dict, Any
from langchain_google_genai import ChatGoogleGenerativeAI
from tools.database_tools import PatientDatabase, DoctorDatabase
from tools.calendar_tools import AppointmentScheduler
from tools.email_tools import EmailService
from utils.validators import validate_date_of_birth, validate_email, validate_phone

class SimpleChatHandler:
    """Simple chat handler without complex workflow."""
    
    def __init__(self):
        self.llm = ChatGoogleGenerativeAI(
            model="gemini-2.5-flash",
            google_api_key=os.getenv("GEMINI_API_KEY"),
            temperature=0.3
        )
        self.patient_db = PatientDatabase()
        self.doctor_db = DoctorDatabase()
        self.scheduler = AppointmentScheduler()
        self.email_service = EmailService()
    
    def process_message(self, user_input: str, conversation_state: Dict) -> Dict[str, Any]:
        """Process user message and return response."""
        try:
            current_step = conversation_state.get('step', 'greeting')
            patient_info = conversation_state.get('patient_info', {})
            
            if current_step == 'greeting' or not patient_info.get('first_name'):
                return self._handle_name_collection(user_input, conversation_state)
            elif not patient_info.get('date_of_birth'):
                return self._handle_dob_collection(user_input, conversation_state)
            elif not patient_info.get('lookup_complete'):
                return self._handle_patient_lookup(user_input, conversation_state)
            elif not patient_info.get('email') and not patient_info.get('is_returning'):
                return self._handle_contact_collection(user_input, conversation_state)
            elif not conversation_state.get('appointment_info', {}).get('doctor_id'):
                return self._handle_doctor_selection(user_input, conversation_state)
            elif not conversation_state.get('appointment_info', {}).get('selected_date'):
                return self._handle_date_selection(user_input, conversation_state)
            elif not conversation_state.get('appointment_info', {}).get('selected_time'):
                return self._handle_time_selection(user_input, conversation_state)
            elif not conversation_state.get('insurance_info', {}).get('insurance_company'):
                return self._handle_insurance_collection(user_input, conversation_state)
            else:
                return self._handle_confirmation(user_input, conversation_state)
                
        except Exception as e:
            return {
                'message': f"I'm having a technical issue. Let's start over. What's your name?",
                'state_updates': {'step': 'greeting'},
                'action': None
            }
    
    def _handle_name_collection(self, user_input: str, state: Dict) -> Dict[str, Any]:
        """Handle name collection."""
        # Simple name extraction
        words = user_input.lower().split()
        name_parts = []
        
        # Look for name after common phrases
        name_triggers = ['name', 'i\'m', 'im', 'my', 'is']
        start_collecting = False
        
        for word in words:
            if word in name_triggers:
                start_collecting = True
                continue
            elif start_collecting and word not in ['is', 'and', 'the']:
                name_parts.append(word.title())
                if len(name_parts) >= 2:
                    break
        
        # If no trigger found, assume first words are names
        if not name_parts:
            for word in words:
                if word not in ['hi', 'hello', 'hey', 'my', 'name', 'is']:
                    name_parts.append(word.title())
                    if len(name_parts) >= 2:
                        break
        
        if len(name_parts) >= 2:
            return {
                'message': f"Nice to meet you, {name_parts[0]}! I need your date of birth to look you up in our system. Please provide it in MM/DD/YYYY format (for example: 01/15/1990).",
                'state_updates': {
                    'patient_info': {
                        'first_name': name_parts[0],
                        'last_name': name_parts[-1]
                    },
                    'step': 'collect_dob'
                },
                'action': None
            }
        elif len(name_parts) == 1:
            return {
                'message': f"Hello {name_parts[0]}! I also need your last name to look you up properly. What's your full name?",
                'state_updates': {
                    'patient_info': {'first_name': name_parts[0]},
                    'step': 'collect_name'
                },
                'action': None
            }
        else:
            return {
                'message': "I didn't catch your name clearly. Could you please tell me your first and last name?",
                'state_updates': {'step': 'collect_name'},
                'action': None
            }
    
    def _handle_dob_collection(self, user_input: str, state: Dict) -> Dict[str, Any]:
        """Handle date of birth collection."""
        # Look for date pattern
        date_pattern = r'\b\d{1,2}[/\-]\d{1,2}[/\-]\d{4}\b'
        date_match = re.search(date_pattern, user_input)
        
        if date_match:
            date_str = date_match.group()
            # Convert to MM/DD/YYYY format
            if '/' in date_str:
                parts = date_str.split('/')
            else:
                parts = date_str.split('-')
            
            if len(parts) == 3:
                month, day, year = parts
                formatted_date = f"{month.zfill(2)}/{day.zfill(2)}/{year}"
                
                if validate_date_of_birth(formatted_date):
                    patient_info = state.get('patient_info', {})
                    patient_info['date_of_birth'] = formatted_date
                    
                    return {
                        'message': f"Perfect! Let me look up {patient_info['first_name']} {patient_info['last_name']} in our system...",
                        'state_updates': {
                            'patient_info': patient_info,
                            'step': 'lookup_patient'
                        },
                        'action': None
                    }
                else:
                    return {
                        'message': "That date doesn't seem valid. Please provide your date of birth in MM/DD/YYYY format (for example: 01/15/1990).",
                        'state_updates': {},
                        'action': None
                    }
        
        return {
            'message': "I need your date of birth in MM/DD/YYYY format to look you up. For example: 01/15/1990.",
            'state_updates': {},
            'action': None
        }
    
    def _handle_patient_lookup(self, user_input: str, state: Dict) -> Dict[str, Any]:
        """Handle patient lookup."""
        patient_info = state.get('patient_info', {})
        
        # Look up patient
        patient = self.patient_db.lookup_patient(
            patient_info.get('first_name', ''),
            patient_info.get('last_name', ''),
            patient_info.get('date_of_birth', '')
        )
        
        if patient:
            # Returning patient
            patient_info.update(patient)
            patient_info['lookup_complete'] = True
            
            return {
                'message': f"""Great! I found you in our system, {patient['first_name']} {patient['last_name']}.

You're a returning patient - your appointment will be 30 minutes.

Which doctor would you like to see?
• Dr. Sarah Johnson - Allergy & Immunology (Main Office)
• Dr. Michael Chen - Allergy & Immunology (Main Office)  
• Dr. Emily Rodriguez - Pulmonology (Wellness Center)

Just tell me the doctor's name or location preference.""",
                'state_updates': {
                    'patient_info': patient_info,
                    'step': 'select_doctor'
                },
                'action': None
            }
        else:
            # New patient
            patient_info['is_returning'] = False
            patient_info['lookup_complete'] = True
            
            return {
                'message': f"""Welcome to MediCare Allergy & Wellness Center, {patient_info['first_name']}!

You're a new patient, so your appointment will be 60 minutes for a comprehensive evaluation.

I need your contact information:
• Phone number
• Email address

Please provide both so we can send you appointment confirmations.""",
                'state_updates': {
                    'patient_info': patient_info,
                    'step': 'collect_contact'
                },
                'action': None
            }
    
    def _handle_contact_collection(self, user_input: str, state: Dict) -> Dict[str, Any]:
        """Handle contact info collection for new patients."""
        patient_info = state.get('patient_info', {})
        
        # Extract phone
        phone_pattern = r'\(?\d{3}\)?[-.\s]?\d{3}[-.\s]?\d{4}'
        phone_match = re.search(phone_pattern, user_input)
        if phone_match and validate_phone(phone_match.group()):
            patient_info['phone'] = phone_match.group()
        
        # Extract email
        email_pattern = r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b'
        email_match = re.search(email_pattern, user_input)
        if email_match and validate_email(email_match.group()):
            patient_info['email'] = email_match.group()
        
        if patient_info.get('phone') and patient_info.get('email'):
            return {
                'message': f"""Perfect! I have your contact information:
• Phone: {patient_info['phone']}
• Email: {patient_info['email']}

Now, which doctor would you like to see?
• Dr. Sarah Johnson - Allergy & Immunology (Main Office)
• Dr. Michael Chen - Allergy & Immunology (Main Office)
• Dr. Emily Rodriguez - Pulmonology (Wellness Center)""",
                'state_updates': {
                    'patient_info': patient_info,
                    'step': 'select_doctor'
                },
                'action': None
            }
        else:
            missing = []
            if not patient_info.get('phone'):
                missing.append("phone number")
            if not patient_info.get('email'):
                missing.append("email address")
            
            return {
                'message': f"I still need your {' and '.join(missing)}. Please provide both your phone number and email address.",
                'state_updates': {'patient_info': patient_info},
                'action': None
            }
    
    def _handle_doctor_selection(self, user_input: str, state: Dict) -> Dict[str, Any]:
        """Handle doctor selection."""
        doctors = self.doctor_db.get_doctors()
        user_input_lower = user_input.lower()
        
        selected_doctor = None
        for doctor in doctors:
            if (doctor['name'].lower() in user_input_lower or
                any(name.lower() in user_input_lower for name in doctor['name'].split()) or
                doctor['location'].lower() in user_input_lower):
                selected_doctor = doctor
                break
        
        if selected_doctor:
            patient_info = state.get('patient_info', {})
            duration = 30 if patient_info.get('is_returning') else 60
            
            # Get available dates
            dates = self.scheduler.get_next_available_dates(selected_doctor['doctor_id'], duration)
            
            if dates:
                from datetime import datetime
                formatted_dates = []
                for date in dates[:5]:
                    date_obj = datetime.strptime(date, '%Y-%m-%d')
                    formatted_dates.append(f"• {date_obj.strftime('%A, %B %d, %Y')}")
                
                return {
                    'message': f"""Excellent! I'll schedule you with {selected_doctor['name']} at {selected_doctor['location']}.

Your {duration}-minute appointment can be scheduled on:
{chr(10).join(formatted_dates)}

Which date works best for you?""",
                    'state_updates': {
                        'appointment_info': {
                            'doctor_id': selected_doctor['doctor_id'],
                            'doctor_name': selected_doctor['name'],
                            'location': selected_doctor['location'],
                            'duration_minutes': duration
                        },
                        'step': 'select_date'
                    },
                    'action': None
                }
            else:
                return {
                    'message': f"I'd like to schedule you with {selected_doctor['name']}, but there are no available appointments in the next two weeks. Would you like to try a different doctor?",
                    'state_updates': {},
                    'action': None
                }
        else:
            return {
                'message': """Please choose from our available doctors:
• Dr. Sarah Johnson - Allergy & Immunology (Main Office)
• Dr. Michael Chen - Allergy & Immunology (Main Office)
• Dr. Emily Rodriguez - Pulmonology (Wellness Center)

You can tell me the doctor's name or location preference.""",
                'state_updates': {},
                'action': None
            }
    
    def _handle_date_selection(self, user_input: str, state: Dict) -> Dict[str, Any]:
        """Handle date selection."""
        appointment_info = state.get('appointment_info', {})
        doctor_id = appointment_info.get('doctor_id')
        duration = appointment_info.get('duration_minutes', 60)
        
        # Get available dates and try to match user input
        dates = self.scheduler.get_next_available_dates(doctor_id, duration)
        
        from datetime import datetime
        selected_date = None
        user_input_lower = user_input.lower()
        
        for date in dates:
            date_obj = datetime.strptime(date, '%Y-%m-%d')
            date_formats = [
                date_obj.strftime('%A').lower(),
                date_obj.strftime('%B %d').lower(),
                date_obj.strftime('%m/%d').lower()
            ]
            
            if any(fmt in user_input_lower for fmt in date_formats):
                selected_date = date
                break
        
        if selected_date:
            # Get time slots for selected date
            slots = self.scheduler.get_available_slots(doctor_id, datetime.strptime(selected_date, '%Y-%m-%d'), duration)
            
            if slots:
                slot_list = []
                for i, slot in enumerate(slots):
                    slot_list.append(f"{i+1}. {slot['display_time']}")
                
                return {
                    'message': f"""Great! Here are the available times for {datetime.strptime(selected_date, '%Y-%m-%d').strftime('%A, %B %d, %Y')}:

{chr(10).join(slot_list)}

Which time slot would you prefer? Just tell me the number (1, 2, 3, etc.).""",
                    'state_updates': {
                        'appointment_info': {
                            **appointment_info,
                            'selected_date': selected_date,
                            'available_slots': slots
                        },
                        'step': 'select_time'
                    },
                    'action': None
                }
        
        # Show available dates again
        formatted_dates = []
        for date in dates[:5]:
            date_obj = datetime.strptime(date, '%Y-%m-%d')
            formatted_dates.append(f"• {date_obj.strftime('%A, %B %d, %Y')}")
        
        return {
            'message': f"""Please choose from these available dates:

{chr(10).join(formatted_dates)}

Which date would you prefer?""",
            'state_updates': {},
            'action': None
        }
    
    def _handle_time_selection(self, user_input: str, state: Dict) -> Dict[str, Any]:
        """Handle time selection."""
        appointment_info = state.get('appointment_info', {})
        slots = appointment_info.get('available_slots', [])
        
        # Try to parse slot number
        import re
        number_match = re.search(r'\b(\d+)\b', user_input)
        
        if number_match:
            try:
                slot_index = int(number_match.group(1)) - 1
                if 0 <= slot_index < len(slots):
                    selected_slot = slots[slot_index]
                    
                    return {
                        'message': f"""Perfect! I have your appointment details:

📅 **Appointment Summary**
• Patient: {state['patient_info']['first_name']} {state['patient_info']['last_name']}
• Doctor: {appointment_info['doctor_name']}
• Date: {datetime.strptime(appointment_info['selected_date'], '%Y-%m-%d').strftime('%A, %B %d, %Y')}
• Time: {selected_slot['display_time']}
• Duration: {appointment_info['duration_minutes']} minutes
• Location: {appointment_info['location']}

Now I need your insurance information:
• Insurance company name
• Member ID number
• Group number (if you have one)

Please provide these details.""",
                        'state_updates': {
                            'appointment_info': {
                                **appointment_info,
                                'selected_slot': selected_slot,
                                'display_time': selected_slot['display_time'],
                                'start_time': selected_slot['start_time'],
                                'end_time': selected_slot['end_time']
                            },
                            'step': 'collect_insurance'
                        },
                        'action': None
                    }
            except (ValueError, IndexError):
                pass
        
        # Show slots again
        slot_list = []
        for i, slot in enumerate(slots):
            slot_list.append(f"{i+1}. {slot['display_time']}")
        
        return {
            'message': f"""Please select a time slot by number:

{chr(10).join(slot_list)}

Just tell me the number (1, 2, 3, etc.).""",
            'state_updates': {},
            'action': None
        }
    
    def _handle_insurance_collection(self, user_input: str, state: Dict) -> Dict[str, Any]:
        """Handle insurance information collection."""
        # Simple extraction - in real app would use more sophisticated parsing
        return {
            'message': f"""Thank you! I'll process your insurance information.

🎉 **Appointment Confirmed!**

You'll receive a confirmation email with:
• Appointment details
• Patient intake form (PDF)
• Pre-visit instructions

Is there anything else I can help you with?""",
            'state_updates': {
                'insurance_info': {'insurance_company': 'Provided'},
                'booking_complete': True,
                'step': 'complete'
            },
            'action': 'send_confirmation'
        }
    
    def _handle_confirmation(self, user_input: str, state: Dict) -> Dict[str, Any]:
        """Handle final confirmation."""
        return {
            'message': "Your appointment is all set! Is there anything else I can help you with today?",
            'state_updates': {},
            'action': None
        }