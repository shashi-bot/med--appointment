from langgraph.graph import StateGraph, END
from langgraph.graph.message import MessageGraph
from typing import TypedDict, Annotated, Dict, Any, List
from langchain_core.messages import HumanMessage, AIMessage
from langchain_google_genai import ChatGoogleGenerativeAI
import operator
import os
from datetime import datetime

from agents.patient_agent import PatientAgent
from agents.scheduler_agent import SchedulerAgent
from agents.reminder_agent import ReminderAgent
from tools.database_tools import PatientDatabase, DoctorDatabase
from tools.calendar_tools import AppointmentScheduler
from tools.email_tools import EmailService
from tools.excel_tools import ExcelExporter
from utils.validators import validate_email, validate_phone, validate_date_of_birth, parse_name

class ConversationState(TypedDict):
    """State structure for the conversation workflow."""
    messages: Annotated[List[Dict], operator.add]
    current_step: str
    patient_info: Dict[str, Any]
    appointment_info: Dict[str, Any]
    insurance_info: Dict[str, Any]
    booking_complete: bool
    appointment_id: str
    next_action: str

class MedicalSchedulingWorkflow:
    """LangGraph workflow for medical appointment scheduling."""
    
    def __init__(self):
        self.llm = ChatGoogleGenerativeAI(
            model="gemini-2.5-flash",
            google_api_key=os.getenv("GEMINI_API_KEY")
        )
        
        # Initialize agents and tools
        self.patient_agent = PatientAgent()
        self.scheduler_agent = SchedulerAgent()
        self.reminder_agent = ReminderAgent()
        
        self.patient_db = PatientDatabase()
        self.doctor_db = DoctorDatabase()
        self.appointment_scheduler = AppointmentScheduler()
        self.email_service = EmailService()
        self.excel_exporter = ExcelExporter()
        
        # Build the workflow graph
        self.workflow = self._build_workflow()
    
    def _build_workflow(self) -> StateGraph:
        """Build the LangGraph workflow."""
        
        # Create the state graph
        workflow = StateGraph(ConversationState)
        
        # Add nodes for each step
        workflow.add_node("greeting", self._greeting_node)
        workflow.add_node("collect_patient_info", self._collect_patient_info_node)
        workflow.add_node("lookup_patient", self._lookup_patient_node)
        workflow.add_node("collect_contact_info", self._collect_contact_info_node)
        workflow.add_node("select_doctor", self._select_doctor_node)
        workflow.add_node("select_date", self._select_date_node)
        workflow.add_node("select_time", self._select_time_node)
        workflow.add_node("collect_insurance", self._collect_insurance_node)
        workflow.add_node("confirm_appointment", self._confirm_appointment_node)
        workflow.add_node("book_appointment", self._book_appointment_node)
        workflow.add_node("send_confirmation", self._send_confirmation_node)
        
        # Set entry point
        workflow.set_entry_point("greeting")
        
        # Add conditional edges
        workflow.add_conditional_edges(
            "greeting",
            self._route_from_greeting,
            {
                "collect_patient_info": "collect_patient_info",
                "end": END
            }
        )
        
        workflow.add_conditional_edges(
            "collect_patient_info",
            self._route_from_patient_info,
            {
                "lookup_patient": "lookup_patient",
                "collect_patient_info": "collect_patient_info",
                "end": END
            }
        )
        
        workflow.add_conditional_edges(
            "lookup_patient",
            self._route_from_lookup,
            {
                "select_doctor": "select_doctor",
                "collect_contact_info": "collect_contact_info",
                "end": END
            }
        )
        
        workflow.add_conditional_edges(
            "collect_contact_info",
            self._route_from_contact_info,
            {
                "select_doctor": "select_doctor",
                "collect_contact_info": "collect_contact_info",
                "end": END
            }
        )
        
        workflow.add_conditional_edges(
            "select_doctor",
            self._route_from_doctor_selection,
            {
                "select_date": "select_date",
                "select_doctor": "select_doctor",
                "end": END
            }
        )
        
        workflow.add_conditional_edges(
            "select_date",
            self._route_from_date_selection,
            {
                "select_time": "select_time",
                "select_date": "select_date",
                "end": END
            }
        )
        
        workflow.add_conditional_edges(
            "select_time",
            self._route_from_time_selection,
            {
                "collect_insurance": "collect_insurance",
                "select_time": "select_time",
                "end": END
            }
        )
        
        workflow.add_conditional_edges(
            "collect_insurance",
            self._route_from_insurance,
            {
                "confirm_appointment": "confirm_appointment",
                "collect_insurance": "collect_insurance",
                "end": END
            }
        )
        
        workflow.add_conditional_edges(
            "confirm_appointment",
            self._route_from_confirmation,
            {
                "book_appointment": "book_appointment",
                "confirm_appointment": "confirm_appointment",
                "end": END
            }
        )
        
        workflow.add_edge("book_appointment", "send_confirmation")
        workflow.add_edge("send_confirmation", END)
        
        return workflow.compile()
    
    def process_message(self, user_input: str, current_state: Dict) -> Dict[str, Any]:
        """Process user message through the workflow."""
        try:
            # Convert current state to workflow state
            workflow_state = ConversationState(
                messages=[{"role": "user", "content": user_input}],
                current_step=current_state.get('step', 'greeting'),
                patient_info=current_state.get('patient_info', {}),
                appointment_info=current_state.get('appointment_info', {}),
                insurance_info=current_state.get('insurance_info', {}),
                booking_complete=current_state.get('booking_complete', False),
                appointment_id=current_state.get('appointment_id', ''),
                next_action=""
            )
            
            # Run the workflow
            result = self.workflow.invoke(workflow_state)
            
            # Extract response and state updates
            response_message = result.get('messages', [])[-1]['content'] if result.get('messages') else "I'm here to help you schedule your appointment."
            
            return {
                'message': response_message,
                'state_updates': {
                    'step': result.get('current_step'),
                    'patient_info': result.get('patient_info'),
                    'appointment_info': result.get('appointment_info'),
                    'insurance_info': result.get('insurance_info'),
                    'booking_complete': result.get('booking_complete')
                },
                'action': result.get('next_action'),
                'appointment_id': result.get('appointment_id'),
                'appointment_data': {
                    **result.get('patient_info', {}),
                    **result.get('appointment_info', {}),
                    **result.get('insurance_info', {}),
                    'appointment_id': result.get('appointment_id')
                }
            }
            
        except Exception as e:
            return {
                'message': f"I apologize, but I encountered a technical issue. Let's try again. Could you please tell me your name and what type of appointment you need?",
                'state_updates': {},
                'action': None
            }
    
    # Node implementations
    def _greeting_node(self, state: ConversationState) -> ConversationState:
        """Handle initial greeting."""
        state['current_step'] = "collect_patient_info"
        state['next_action'] = "collect_info"
        
        greeting_message = """Hello! Welcome to MediCare Allergy & Wellness Center. I'm your AI scheduling assistant, here to help you book your appointment.

To get started, I'll need some basic information:
1. Your full name
2. Your date of birth (MM/DD/YYYY format)
3. Which doctor you'd like to see or what type of appointment you need

You can share all this information now, or we can go step by step. How would you prefer to proceed?"""
        
        state['messages'].append({"role": "assistant", "content": greeting_message})
        return state
    
    def _collect_patient_info_node(self, state: ConversationState) -> ConversationState:
        """Collect basic patient information."""
        user_message = state['messages'][-1]['content'].lower()
        
        # Simple pattern matching instead of LLM for basic info extraction
        try:
            
            # Simple name extraction without LLM
            words = user_message.split()
            name_extracted = False
            
            # Look for name patterns
            for i, word in enumerate(words):
                if word in ["name", "i'm", "im", "my", "is"]:
                    if i + 1 < len(words):
                        name_parts = []
                        j = i + 1
                        while j < len(words) and not any(char.isdigit() for char in words[j]):
                            if words[j] not in ["is", "am", "born", "and", "the"]:
                                name_parts.append(words[j].title())
                            j += 1
                            if len(name_parts) >= 2:
                                break
                        
                        if len(name_parts) >= 2:
                            state['patient_info']['first_name'] = name_parts[0]
                            state['patient_info']['last_name'] = name_parts[-1]
                            name_extracted = True
                            break
                elif i == 0 and not word in ["hi", "hello", "hey", "my"]:
                    # If message starts with names directly
                    name_parts = []
                    j = i
                    while j < len(words) and not any(char.isdigit() for char in words[j]):
                        if words[j] not in ["is", "am", "born", "and", "the"]:
                            name_parts.append(words[j].title())
                        j += 1
                        if len(name_parts) >= 2:
                            break
                    
                    if len(name_parts) >= 2:
                        state['patient_info']['first_name'] = name_parts[0]
                        state['patient_info']['last_name'] = name_parts[-1]
                        name_extracted = True
                        break
                
            # Look for date patterns
            import re
            original_message = state['messages'][-1]['content']
            date_pattern = r'\b\d{1,2}[/\-]\d{1,2}[/\-]\d{4}\b'
            date_match = re.search(date_pattern, original_message)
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
                        state['patient_info']['date_of_birth'] = formatted_date
                
            if name_extracted and state['patient_info'].get('date_of_birth'):
                state['current_step'] = "lookup_patient"
                state['next_action'] = "lookup"
                state['messages'].append({
                    "role": "assistant", 
                    "content": f"Thank you, {state['patient_info']['first_name']}! Let me look you up in our system..."
                })
            elif name_extracted:
                state['messages'].append({
                    "role": "assistant",
                    "content": f"Nice to meet you, {state['patient_info']['first_name']}! I still need your date of birth (MM/DD/YYYY format) to look you up in our system."
                })
            else:
                missing_info = []
                if not name_extracted:
                    missing_info.append("your full name")
                if not state['patient_info'].get('date_of_birth'):
                    missing_info.append("your date of birth (MM/DD/YYYY)")
                
                state['messages'].append({
                    "role": "assistant",
                    "content": f"I still need {' and '.join(missing_info)}. Could you please provide this information?"
                })
                
        except Exception as e:
            state['messages'].append({
                "role": "assistant",
                "content": "Could you please provide your full name and date of birth so I can help you schedule your appointment?"
            })
        
        return state
    
    def _lookup_patient_node(self, state: ConversationState) -> ConversationState:
        """Look up patient in database."""
        patient_info = state['patient_info']
        
        try:
            # Look up patient
            patient = self.patient_db.lookup_patient(
                patient_info.get('first_name', ''),
                patient_info.get('last_name', ''),
                patient_info.get('date_of_birth', '')
            )
            
            if patient:
                # Update patient info with database data
                state['patient_info'].update(patient)
                state['current_step'] = "select_doctor"
                state['next_action'] = "select_doctor"
                
                visit_history = f"Your last visit was on {patient['last_visit']}" if patient.get('last_visit') else "I don't see any recent visits"
                
                message = f"""Great! I found you in our system, {patient['first_name']} {patient['last_name']}.

You're a {'returning' if patient.get('is_returning') else 'previous'} patient. {visit_history}.

Since you're a {'returning' if patient.get('is_returning') else 'previous'} patient, your appointment will be approximately {30 if patient.get('is_returning') else 60} minutes.

Now, which doctor would you like to see? We have:
- Dr. Sarah Johnson - Allergy & Immunology (Main Office)  
- Dr. Michael Chen - Allergy & Immunology (Main Office)
- Dr. Emily Rodriguez - Pulmonology (Wellness Center)

You can tell me the doctor's name or just say which location you prefer."""
                
                state['messages'].append({"role": "assistant", "content": message})
            else:
                # New patient
                state['patient_info']['is_returning'] = False
                state['current_step'] = "collect_contact_info"
                state['next_action'] = "collect_contact"
                
                message = f"""Welcome to MediCare Allergy & Wellness Center, {patient_info['first_name']}!

I don't see you in our system, so you'll be a new patient. New patient appointments are typically 60 minutes to allow time for a comprehensive evaluation.

To continue, I need your contact information:
1. Phone number
2. Email address
3. Which doctor you'd prefer to see

Our available doctors are:
- Dr. Sarah Johnson - Allergy & Immunology (Main Office)
- Dr. Michael Chen - Allergy & Immunology (Main Office)  
- Dr. Emily Rodriguez - Pulmonology (Wellness Center)

Please share your contact information and doctor preference."""
                
                state['messages'].append({"role": "assistant", "content": message})
                
        except Exception as e:
            state['messages'].append({
                "role": "assistant",
                "content": "I'm having trouble accessing our patient database. Let's continue with scheduling. Which doctor would you like to see?"
            })
            state['current_step'] = "collect_contact_info"
        
        return state
    
    def _collect_contact_info_node(self, state: ConversationState) -> ConversationState:
        """Collect contact information for new patients."""
        user_message = state['messages'][-1]['content']
        
        # Extract contact information
        import re
        
        # Extract phone number
        phone_pattern = r'\(?\d{3}\)?[-.\s]?\d{3}[-.\s]?\d{4}'
        phone_match = re.search(phone_pattern, user_message)
        if phone_match:
            phone = phone_match.group()
            if validate_phone(phone):
                state['patient_info']['phone'] = phone
        
        # Extract email
        email_pattern = r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b'
        email_match = re.search(email_pattern, user_message)
        if email_match:
            email = email_match.group()
            if validate_email(email):
                state['patient_info']['email'] = email
        
        # Check if we have required contact info
        has_phone = bool(state['patient_info'].get('phone'))
        has_email = bool(state['patient_info'].get('email'))
        
        if has_phone and has_email:
            state['current_step'] = "select_doctor"
            state['next_action'] = "select_doctor"
            
            message = f"""Perfect! I have your contact information:
- Phone: {state['patient_info']['phone']}
- Email: {state['patient_info']['email']}

Now let's find you an appointment. Which doctor would you prefer?

Our available doctors are:
- Dr. Sarah Johnson - Allergy & Immunology (Main Office)
- Dr. Michael Chen - Allergy & Immunology (Main Office)
- Dr. Emily Rodriguez - Pulmonology (Wellness Center)

You can tell me the doctor's name or the location you prefer."""
            
            state['messages'].append({"role": "assistant", "content": message})
        else:
            missing = []
            if not has_phone:
                missing.append("phone number")
            if not has_email:
                missing.append("email address")
            
            state['messages'].append({
                "role": "assistant",
                "content": f"I still need your {' and '.join(missing)}. Please provide a valid phone number and email address."
            })
        
        return state
    
    def _select_doctor_node(self, state: ConversationState) -> ConversationState:
        """Handle doctor selection."""
        user_message = state['messages'][-1]['content']
        
        # Find matching doctor
        doctors = self.doctor_db.get_doctors()
        user_input_lower = user_message.lower()
        
        selected_doctor = None
        for doctor in doctors:
            if (doctor['name'].lower() in user_input_lower or
                any(name.lower() in user_input_lower for name in doctor['name'].split()) or
                doctor['location'].lower() in user_input_lower or
                doctor['specialty'].lower() in user_input_lower):
                selected_doctor = doctor
                break
        
        if selected_doctor:
            state['appointment_info']['doctor_id'] = selected_doctor['doctor_id']
            state['appointment_info']['doctor_name'] = selected_doctor['name']
            state['appointment_info']['location'] = selected_doctor['location']
            state['current_step'] = "select_date"
            state['next_action'] = "select_date"
            
            # Get available dates
            duration = 30 if state['patient_info'].get('is_returning') else 60
            dates = self.appointment_scheduler.get_next_available_dates(selected_doctor['doctor_id'], duration)
            
            if dates:
                formatted_dates = []
                for date in dates[:5]:
                    date_obj = datetime.strptime(date, '%Y-%m-%d')
                    formatted_dates.append(f"- {date_obj.strftime('%A, %B %d, %Y')}")
                
                message = f"""Excellent! I'll schedule you with {selected_doctor['name']} ({selected_doctor['specialty']}) at {selected_doctor['location']}.

Your appointment will be approximately {duration} minutes.

Here are the next available dates:
{chr(10).join(formatted_dates)}

Which date works best for you?"""
            else:
                message = f"I'd be happy to schedule you with {selected_doctor['name']}, but there are no available appointments in the next two weeks. Would you like to try a different doctor?"
                state['current_step'] = "select_doctor"
            
            state['messages'].append({"role": "assistant", "content": message})
        else:
            # Show doctor options again
            doctor_list = []
            for doctor in doctors:
                doctor_list.append(f"- {doctor['name']} - {doctor['specialty']} at {doctor['location']}")
            
            message = f"""Please choose from our available doctors:

{chr(10).join(doctor_list)}

You can tell me the doctor's name, specialty, or location preference."""
            
            state['messages'].append({"role": "assistant", "content": message})
        
        return state
    
    def _select_date_node(self, state: ConversationState) -> ConversationState:
        """Handle date selection."""
        user_message = state['messages'][-1]['content']
        doctor_id = state['appointment_info'].get('doctor_id')
        duration = 30 if state['patient_info'].get('is_returning') else 60
        
        # Parse date from user input
        from datetime import datetime, timedelta
        
        # Get available dates
        dates = self.appointment_scheduler.get_next_available_dates(doctor_id, duration)
        
        # Try to match user input with available dates
        selected_date = None
        user_input_lower = user_message.lower()
        
        for date in dates:
            date_obj = datetime.strptime(date, '%Y-%m-%d')
            date_formats = [
                date_obj.strftime('%A').lower(),  # Monday
                date_obj.strftime('%B %d').lower(),  # January 15
                date_obj.strftime('%m/%d').lower(),  # 01/15
                date_obj.strftime('%B %d, %Y').lower(),  # January 15, 2024
            ]
            
            if any(fmt in user_input_lower for fmt in date_formats):
                selected_date = date
                break
        
        # Check for relative dates
        if not selected_date:
            today = datetime.now().date()
            if "tomorrow" in user_input_lower:
                tomorrow = today + timedelta(days=1)
                selected_date = tomorrow.strftime('%Y-%m-%d') if tomorrow.strftime('%Y-%m-%d') in dates else None
            elif "monday" in user_input_lower:
                days_until_monday = (7 - today.weekday()) % 7
                if days_until_monday == 0:
                    days_until_monday = 7
                next_monday = today + timedelta(days=days_until_monday)
                selected_date = next_monday.strftime('%Y-%m-%d') if next_monday.strftime('%Y-%m-%d') in dates else None
        
        if selected_date:
            state['appointment_info']['appointment_date'] = selected_date
            state['current_step'] = "select_time"
            state['next_action'] = "select_time"
            
            # Get available time slots
            appointment_date = datetime.strptime(selected_date, '%Y-%m-%d')
            slots = self.appointment_scheduler.get_available_slots(doctor_id, appointment_date, duration)
            
            if slots:
                slot_list = []
                for i, slot in enumerate(slots):
                    slot_list.append(f"{i+1}. {slot['display_time']}")
                
                message = f"""Great! Here are the available appointment times for {appointment_date.strftime('%A, %B %d, %Y')}:

{chr(10).join(slot_list)}

Which time slot would you prefer? You can tell me the number (1, 2, 3, etc.) or the specific time."""
            else:
                message = f"Unfortunately, there are no available appointments on {appointment_date.strftime('%A, %B %d, %Y')}. Please choose a different date."
                state['current_step'] = "select_date"
            
            state['messages'].append({"role": "assistant", "content": message})
        else:
            # Show available dates again
            formatted_dates = []
            for date in dates[:5]:
                date_obj = datetime.strptime(date, '%Y-%m-%d')
                formatted_dates.append(f"- {date_obj.strftime('%A, %B %d, %Y')}")
            
            message = f"""Please choose from these available dates:

{chr(10).join(formatted_dates)}

You can tell me the day of the week, specific date, or just say which one you prefer."""
            
            state['messages'].append({"role": "assistant", "content": message})
        
        return state
    
    def _select_time_node(self, state: ConversationState) -> ConversationState:
        """Handle time slot selection."""
        user_message = state['messages'][-1]['content']
        doctor_id = state['appointment_info'].get('doctor_id')
        selected_date = state['appointment_info'].get('appointment_date')
        duration = 30 if state['patient_info'].get('is_returning') else 60
        
        # Get available slots
        appointment_date = datetime.strptime(selected_date, '%Y-%m-%d')
        slots = self.appointment_scheduler.get_available_slots(doctor_id, appointment_date, duration)
        
        selected_slot = None
        user_input_lower = user_message.lower()
        
        # Try to match by slot number
        for i in range(len(slots)):
            if str(i + 1) in user_message or f"slot {i + 1}" in user_input_lower:
                selected_slot = slots[i]
                break
        
        # Try to match by time
        if not selected_slot:
            for slot in slots:
                slot_time = slot['start_time']
                if slot_time in user_message or slot['display_time'] in user_message:
                    selected_slot = slot
                    break
        
        if selected_slot:
            state['appointment_info']['start_time'] = selected_slot['start_time']
            state['appointment_info']['end_time'] = selected_slot['end_time']
            state['appointment_info']['display_time'] = selected_slot['display_time']
            state['appointment_info']['duration_minutes'] = duration
            state['current_step'] = "collect_insurance"
            state['next_action'] = "collect_insurance"
            
            message = f"""Perfect! I have your appointment scheduled for:

📅 **Appointment Details**
- **Date**: {appointment_date.strftime('%A, %B %d, %Y')}
- **Time**: {selected_slot['display_time']}
- **Duration**: {duration} minutes
- **Doctor**: {state['appointment_info']['doctor_name']}
- **Location**: {state['appointment_info']['location']}

Before I finalize this appointment, I need to collect your insurance information to verify coverage:

1. Insurance company name
2. Member ID number  
3. Group number (if you have one)

Please provide your insurance information."""
            
            state['messages'].append({"role": "assistant", "content": message})
        else:
            # Show time slots again
            slot_list = []
            for i, slot in enumerate(slots):
                slot_list.append(f"{i+1}. {slot['display_time']}")
            
            message = f"""Please select from these available time slots:

{chr(10).join(slot_list)}

Tell me the number (1, 2, 3, etc.) or the specific time you prefer."""
            
            state['messages'].append({"role": "assistant", "content": message})
        
        return state
    
    def _collect_insurance_node(self, state: ConversationState) -> ConversationState:
        """Collect insurance information."""
        user_message = state['messages'][-1]['content']
        
        # Extract insurance information
        words = user_message.split()
        
        # Look for insurance company names
        insurance_companies = ["blue cross", "aetna", "cigna", "unitedhealth", "humana", "medicare", "medicaid"]
        for company in insurance_companies:
            if company.replace(" ", "").lower() in user_message.lower().replace(" ", ""):
                state['insurance_info']['insurance_company'] = company.title()
                break
        
        # Look for member ID (alphanumeric string)
        import re
        member_id_pattern = r'\b[A-Za-z0-9]{6,20}\b'
        member_matches = re.findall(member_id_pattern, user_message)
        if member_matches:
            state['insurance_info']['member_id'] = member_matches[0]
        
        # Look for group number (usually starts with GRP or is numeric)
        group_pattern = r'(?:group|grp)?\s*[A-Za-z0-9]{3,10}'
        group_match = re.search(group_pattern, user_message, re.IGNORECASE)
        if group_match:
            state['insurance_info']['group_number'] = group_match.group().strip()
        
        # Check if we have required insurance info
        has_company = bool(state['insurance_info'].get('insurance_company'))
        has_member_id = bool(state['insurance_info'].get('member_id'))
        
        if has_company and has_member_id:
            state['current_step'] = "confirm_appointment"
            state['next_action'] = "confirm"
            
            # Generate appointment summary
            patient_info = state['patient_info']
            appointment_info = state['appointment_info']
            insurance_info = state['insurance_info']
            
            message = f"""Excellent! I have all the information needed for your appointment.

📋 **APPOINTMENT CONFIRMATION**

**Patient Information:**
- Name: {patient_info.get('first_name', '')} {patient_info.get('last_name', '')}
- Date of Birth: {patient_info.get('date_of_birth', '')}
- Phone: {patient_info.get('phone', '')}
- Email: {patient_info.get('email', '')}

**Appointment Details:**
- Doctor: {appointment_info.get('doctor_name', '')}
- Date: {datetime.strptime(appointment_info.get('appointment_date', ''), '%Y-%m-%d').strftime('%A, %B %d, %Y')}
- Time: {appointment_info.get('display_time', '')}
- Duration: {appointment_info.get('duration_minutes', '')} minutes
- Location: {appointment_info.get('location', '')}
- Type: {'Follow-up' if patient_info.get('is_returning') else 'New Patient'} Appointment

**Insurance Information:**
- Company: {insurance_info.get('insurance_company', '')}
- Member ID: {insurance_info.get('member_id', '')}
- Group Number: {insurance_info.get('group_number', 'Not provided')}

Please confirm this information is correct by typing "confirm" or "yes". If you need to make any changes, please let me know what needs to be updated."""
            
            state['messages'].append({"role": "assistant", "content": message})
        else:
            missing = []
            if not has_company:
                missing.append("insurance company name")
            if not has_member_id:
                missing.append("member ID")
            
            message = f"""I still need your {' and '.join(missing)}.

Please provide:
- Insurance company name (like Blue Cross, Aetna, Cigna, etc.)
- Member ID number (found on your insurance card)
- Group number (if you have one)

You can share all this information in one message."""
            
            state['messages'].append({"role": "assistant", "content": message})
        
        return state
    
    def _confirm_appointment_node(self, state: ConversationState) -> ConversationState:
        """Handle appointment confirmation."""
        user_message = state['messages'][-1]['content'].lower()
        
        if any(word in user_message for word in ["confirm", "yes", "correct", "looks good", "book it"]):
            state['current_step'] = "book_appointment"
            state['next_action'] = "book"
            
            state['messages'].append({
                "role": "assistant",
                "content": "Perfect! I'm booking your appointment now. This will just take a moment..."
            })
        else:
            state['messages'].append({
                "role": "assistant",
                "content": "What would you like to change? Please let me know what information needs to be updated."
            })
        
        return state
    
    def _book_appointment_node(self, state: ConversationState) -> ConversationState:
        """Book the appointment."""
        try:
            # Prepare appointment data
            appointment_data = {
                'patient_id': state['patient_info'].get('patient_id', ''),
                'doctor_id': state['appointment_info']['doctor_id'],
                'appointment_date': state['appointment_info']['appointment_date'],
                'start_time': state['appointment_info']['start_time'],
                'end_time': state['appointment_info']['end_time'],
                'duration_minutes': state['appointment_info']['duration_minutes'],
                'patient_name': f"{state['patient_info']['first_name']} {state['patient_info']['last_name']}",
                'doctor_name': state['appointment_info']['doctor_name'],
                'location': state['appointment_info']['location'],
                'is_new_patient': not state['patient_info'].get('is_returning', False)
            }
            
            # Book appointment
            appointment_id = self.appointment_scheduler.book_appointment(appointment_data)
            
            if appointment_id:
                state['appointment_id'] = appointment_id
                state['booking_complete'] = True
                state['current_step'] = "send_confirmation"
                state['next_action'] = "send_confirmation"
                
                message = f"""🎉 **Appointment Successfully Booked!**

Your appointment ID is: **{appointment_id}**

I'm now sending you a confirmation email with:
- Appointment details
- Patient intake forms (PDF attachment)  
- Pre-visit instructions
- Important reminders

You'll receive this email at: {state['patient_info']['email']}

Please complete the intake forms and bring them to your appointment. If allergy testing is planned, remember to stop antihistamines 7 days before your visit.

Is there anything else I can help you with today?"""
                
                state['messages'].append({"role": "assistant", "content": message})
            else:
                state['messages'].append({
                    "role": "assistant",
                    "content": "I'm sorry, but there was an issue booking your appointment. Please call us at (555) 123-4567 to complete your booking."
                })
                
        except Exception as e:
            state['messages'].append({
                "role": "assistant", 
                "content": "I encountered a technical issue while booking your appointment. Please call us at (555) 123-4567 and we'll be happy to help you schedule."
            })
        
        return state
    
    def _send_confirmation_node(self, state: ConversationState) -> ConversationState:
        """Send confirmation email."""
        try:
            # Prepare email data
            appointment_data = {
                **state['patient_info'],
                **state['appointment_info'],
                **state['insurance_info'],
                'appointment_id': state['appointment_id']
            }
            
            # Send confirmation email
            patient_email = state['patient_info']['email']
            success = self.email_service.send_appointment_confirmation(patient_email, appointment_data)
            
            if success:
                # Update appointment record
                self.appointment_scheduler.update_appointment_status(
                    state['appointment_id'],
                    'confirmed',
                    forms_sent=True
                )
                
                state['next_action'] = "export_appointment"
                
                final_message = """✅ **Confirmation Email Sent Successfully!**

You should receive the email within a few minutes. The email includes:
- Complete appointment details
- Patient intake form (PDF)
- Pre-visit instructions
- Office contact information

**Important Reminders:**
- Arrive 15 minutes early for check-in
- Bring your insurance card and photo ID
- Complete the intake forms before your visit
- If allergy testing is planned, stop antihistamines 7 days before

Thank you for choosing MediCare Allergy & Wellness Center! We look forward to seeing you."""
                
                state['messages'].append({"role": "assistant", "content": final_message})
            else:
                state['messages'].append({
                    "role": "assistant",
                    "content": "Your appointment is booked, but there was an issue sending the confirmation email. Please call us at (555) 123-4567 for your appointment details."
                })
                
        except Exception as e:
            state['messages'].append({
                "role": "assistant",
                "content": "Your appointment is booked successfully! You'll receive a confirmation call from our office within 24 hours."
            })
        
        return state
    
    # Routing functions
    def _route_from_greeting(self, state: ConversationState) -> str:
        return "collect_patient_info"
    
    def _route_from_patient_info(self, state: ConversationState) -> str:
        patient_info = state['patient_info']
        if patient_info.get('first_name') and patient_info.get('last_name') and patient_info.get('date_of_birth'):
            return "lookup_patient"
        return "collect_patient_info"
    
    def _route_from_lookup(self, state: ConversationState) -> str:
        if state['patient_info'].get('is_returning') is False:
            return "collect_contact_info"
        return "select_doctor"
    
    def _route_from_contact_info(self, state: ConversationState) -> str:
        if state['patient_info'].get('phone') and state['patient_info'].get('email'):
            return "select_doctor"
        return "collect_contact_info"
    
    def _route_from_doctor_selection(self, state: ConversationState) -> str:
        if state['appointment_info'].get('doctor_id'):
            return "select_date"
        return "select_doctor"
    
    def _route_from_date_selection(self, state: ConversationState) -> str:
        if state['appointment_info'].get('appointment_date'):
            return "select_time"
        return "select_date"
    
    def _route_from_time_selection(self, state: ConversationState) -> str:
        if state['appointment_info'].get('start_time'):
            return "collect_insurance"
        return "select_time"
    
    def _route_from_insurance(self, state: ConversationState) -> str:
        insurance_info = state['insurance_info']
        if insurance_info.get('insurance_company') and insurance_info.get('member_id'):
            return "confirm_appointment"
        return "collect_insurance"
    
    def _route_from_confirmation(self, state: ConversationState) -> str:
        if state['current_step'] == "book_appointment":
            return "book_appointment"
        return "confirm_appointment"
