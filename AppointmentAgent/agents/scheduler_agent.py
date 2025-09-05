from langchain.tools import Tool
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_core.prompts import ChatPromptTemplate, MessagesPlaceholder
from tools.database_tools import DoctorDatabase
from tools.calendar_tools import AppointmentScheduler
from datetime import datetime, timedelta
from typing import Dict, List
import os

class SchedulerAgent:
    """Agent responsible for appointment scheduling and calendar management."""
    
    def __init__(self):
        self.llm = ChatGoogleGenerativeAI(
            model="gemini-2.5-flash",
            google_api_key=os.getenv("GEMINI_API_KEY")
        )
        self.doctor_db = DoctorDatabase()
        self.scheduler = AppointmentScheduler()
        self._create_tools()
    
    def _create_tools(self):
        """Create tools for scheduling operations."""
        self.tools = [
            Tool(
                name="get_doctors",
                description="Get list of available doctors and their specialties",
                func=self._get_doctors_tool
            ),
            Tool(
                name="find_doctor",
                description="Find doctor by name or specialty",
                func=self._find_doctor_tool
            ),
            Tool(
                name="get_available_slots",
                description="Get available appointment slots for a doctor",
                func=self._get_available_slots_tool
            ),
            Tool(
                name="book_appointment",
                description="Book an appointment slot",
                func=self._book_appointment_tool
            ),
            Tool(
                name="get_next_available_dates",
                description="Get next available dates for a doctor",
                func=self._get_next_available_dates_tool
            )
        ]
    
    def _get_doctors_tool(self, query: str) -> str:
        """Get list of available doctors."""
        try:
            doctors = self.doctor_db.get_doctors()
            if not doctors:
                return "No doctors available at this time."
            
            doctor_list = []
            for doctor in doctors:
                doctor_list.append(
                    f"- {doctor['name']} - {doctor['specialty']} at {doctor['location']}"
                )
            
            return f"Available doctors:\n" + "\n".join(doctor_list)
        except Exception as e:
            return f"Error retrieving doctors: {str(e)}"
    
    def _find_doctor_tool(self, query: str) -> str:
        """Find doctor by name or specialty."""
        try:
            doctors = self.doctor_db.get_doctors()
            query_lower = query.lower()
            
            matching_doctors = []
            for doctor in doctors:
                if (query_lower in doctor['name'].lower() or 
                    query_lower in doctor['specialty'].lower() or
                    query_lower in doctor['location'].lower()):
                    matching_doctors.append(doctor)
            
            if not matching_doctors:
                return f"No doctors found matching '{query}'. Available doctors:\n" + self._get_doctors_tool("")
            
            if len(matching_doctors) == 1:
                doctor = matching_doctors[0]
                return f"Found: {doctor['name']} - {doctor['specialty']} at {doctor['location']} (ID: {doctor['doctor_id']})"
            else:
                doctor_list = []
                for doctor in matching_doctors:
                    doctor_list.append(f"- {doctor['name']} - {doctor['specialty']} at {doctor['location']} (ID: {doctor['doctor_id']})")
                return f"Multiple doctors found:\n" + "\n".join(doctor_list)
                
        except Exception as e:
            return f"Error finding doctor: {str(e)}"
    
    def _get_available_slots_tool(self, query: str) -> str:
        """Get available appointment slots."""
        try:
            # Parse query: "doctor_id:D001,date:2024-01-15,duration:60"
            params = {}
            for param in query.split(","):
                if ":" in param:
                    key, value = param.split(":", 1)
                    params[key.strip()] = value.strip()
            
            doctor_id = params.get('doctor_id')
            date_str = params.get('date')
            duration = int(params.get('duration', 60))
            
            if not doctor_id or not date_str:
                return "Error: Please provide doctor_id and date"
            
            appointment_date = datetime.strptime(date_str, '%Y-%m-%d')
            slots = self.scheduler.get_available_slots(doctor_id, appointment_date, duration)
            
            if not slots:
                return f"No available slots found for {date_str}. Please try another date."
            
            slot_list = []
            for i, slot in enumerate(slots):
                slot_list.append(f"{i+1}. {slot['display_time']}")
            
            return f"Available appointment slots for {date_str}:\n" + "\n".join(slot_list)
            
        except Exception as e:
            return f"Error getting available slots: {str(e)}"
    
    def _get_next_available_dates_tool(self, query: str) -> str:
        """Get next available dates for a doctor."""
        try:
            # Parse query: "doctor_id:D001,duration:60"
            params = {}
            for param in query.split(","):
                if ":" in param:
                    key, value = param.split(":", 1)
                    params[key.strip()] = value.strip()
            
            doctor_id = params.get('doctor_id')
            duration = int(params.get('duration', 60))
            
            if not doctor_id:
                return "Error: Please provide doctor_id"
            
            dates = self.scheduler.get_next_available_dates(doctor_id, duration)
            
            if not dates:
                return "No available dates found in the next two weeks."
            
            formatted_dates = []
            for date in dates:
                date_obj = datetime.strptime(date, '%Y-%m-%d')
                formatted_dates.append(f"- {date_obj.strftime('%A, %B %d, %Y')} ({date})")
            
            return f"Next available dates:\n" + "\n".join(formatted_dates)
            
        except Exception as e:
            return f"Error getting next available dates: {str(e)}"
    
    def _book_appointment_tool(self, appointment_data: str) -> str:
        """Book an appointment."""
        try:
            # This would be called by the orchestrating agent with complete appointment data
            return "Appointment booking initiated. Please confirm all details before finalizing."
        except Exception as e:
            return f"Error booking appointment: {str(e)}"
    
    def process_scheduling_request(self, user_input: str, conversation_state: Dict) -> str:
        """Process scheduling request and return response."""
        try:
            patient_info = conversation_state.get('patient_info', {})
            appointment_info = conversation_state.get('appointment_info', {})
            
            # Determine what the user is asking for
            scheduling_prompt = f"""Analyze this user message for scheduling intent: "{user_input}"

Patient context:
- Name: {patient_info.get('first_name', '')} {patient_info.get('last_name', '')}
- Returning patient: {patient_info.get('is_returning', False)}
- Duration needed: {60 if not patient_info.get('is_returning', False) else 30} minutes

Current appointment info: {appointment_info}

Determine the user's intent:
1. Doctor selection/preference
2. Date preference
3. Time preference
4. Location preference
5. Appointment confirmation

Respond with appropriate next steps for scheduling."""
            
            response = self.llm.invoke(scheduling_prompt)
            
            # Process based on current scheduling step
            if not appointment_info.get('doctor_id'):
                return self._handle_doctor_selection(user_input, patient_info)
            elif not appointment_info.get('preferred_date'):
                return self._handle_date_selection(user_input, patient_info, appointment_info)
            elif not appointment_info.get('selected_slot'):
                return self._handle_time_selection(user_input, patient_info, appointment_info)
            else:
                return self._handle_appointment_confirmation(user_input, patient_info, appointment_info)
                
        except Exception as e:
            return f"I apologize for the technical difficulty. Let's continue with scheduling your appointment. Which doctor would you prefer to see?"
    
    def _handle_doctor_selection(self, user_input: str, patient_info: Dict) -> str:
        """Handle doctor selection process."""
        try:
            # Find doctor based on user input
            doctors = self.doctor_db.get_doctors()
            user_input_lower = user_input.lower()
            
            matching_doctors = []
            for doctor in doctors:
                if (user_input_lower in doctor['name'].lower() or 
                    user_input_lower in doctor['specialty'].lower() or
                    "any" in user_input_lower or "anyone" in user_input_lower):
                    matching_doctors.append(doctor)
            
            if not matching_doctors:
                # Show all available doctors
                doctor_list = []
                for doctor in doctors:
                    doctor_list.append(f"- {doctor['name']} - {doctor['specialty']} at {doctor['location']}")
                
                return f"""I'd be happy to help you choose a doctor. We have these specialists available:

{chr(10).join(doctor_list)}

Which doctor would you prefer, or would you like me to recommend one based on your needs?"""
            
            elif len(matching_doctors) == 1:
                doctor = matching_doctors[0]
                duration = 30 if patient_info.get('is_returning', False) else 60
                
                # Get next available dates for this doctor
                dates = self.scheduler.get_next_available_dates(doctor['doctor_id'], duration)
                
                if dates:
                    formatted_dates = []
                    for date in dates[:5]:  # Show first 5 dates
                        date_obj = datetime.strptime(date, '%Y-%m-%d')
                        formatted_dates.append(f"- {date_obj.strftime('%A, %B %d, %Y')}")
                    
                    return f"""Excellent choice! I'll schedule you with {doctor['name']} ({doctor['specialty']}) at {doctor['location']}.

As a {'returning' if patient_info.get('is_returning', False) else 'new'} patient, your appointment will be approximately {duration} minutes.

Here are the next available dates:
{chr(10).join(formatted_dates)}

Which date works best for you?"""
                else:
                    return f"I'd be happy to schedule you with {doctor['name']}, but there are no available appointments in the next two weeks. Would you like to try a different doctor?"
            
            else:
                doctor_list = []
                for doctor in matching_doctors:
                    doctor_list.append(f"- {doctor['name']} - {doctor['specialty']} at {doctor['location']}")
                
                return f"""I found multiple doctors that might work for you:

{chr(10).join(doctor_list)}

Please let me know which specific doctor you'd prefer."""
                
        except Exception as e:
            return "Let me show you our available doctors. Which specialty or doctor are you interested in seeing?"
    
    def _handle_date_selection(self, user_input: str, patient_info: Dict, appointment_info: Dict) -> str:
        """Handle date selection process."""
        try:
            doctor_id = appointment_info.get('doctor_id')
            if not doctor_id:
                return "I need to know which doctor you'd like to see first."
            
            # Parse date from user input
            date_parsing_prompt = f"""Extract a specific date from this user message: "{user_input}"

Look for:
- Specific dates (January 15, 01/15, etc.)
- Relative dates (tomorrow, next week, etc.)  
- Day preferences (Monday, Tuesday, etc.)

Convert to YYYY-MM-DD format if possible. If no specific date, return "NO_DATE".

Today's date: {datetime.now().strftime('%Y-%m-%d')}"""
            
            response = self.llm.invoke(date_parsing_prompt)
            parsed_date = response.content.strip()
            
            if "NO_DATE" not in parsed_date and len(parsed_date) == 10:
                # User provided a specific date
                try:
                    appointment_date = datetime.strptime(parsed_date, '%Y-%m-%d')
                    duration = 30 if patient_info.get('is_returning', False) else 60
                    
                    slots = self.scheduler.get_available_slots(doctor_id, appointment_date, duration)
                    
                    if slots:
                        slot_list = []
                        for i, slot in enumerate(slots):
                            slot_list.append(f"{i+1}. {slot['display_time']}")
                        
                        return f"""Great! Here are the available appointment times for {appointment_date.strftime('%A, %B %d, %Y')}:

{chr(10).join(slot_list)}

Which time slot would you prefer?"""
                    else:
                        return f"Unfortunately, there are no available appointments on {appointment_date.strftime('%A, %B %d, %Y')}. Would you like to try a different date?"
                        
                except ValueError:
                    pass
            
            # User didn't provide a specific date or parsing failed
            duration = 30 if patient_info.get('is_returning', False) else 60
            dates = self.scheduler.get_next_available_dates(doctor_id, duration)
            
            if dates:
                formatted_dates = []
                for date in dates[:5]:
                    date_obj = datetime.strptime(date, '%Y-%m-%d')
                    formatted_dates.append(f"- {date_obj.strftime('%A, %B %d, %Y')}")
                
                return f"""I can help you find a good date. Here are the next available options:

{chr(10).join(formatted_dates)}

Please let me know which date you prefer, or if you had a different date in mind."""
            else:
                return "I don't have any available appointments in the next two weeks. Would you like to try a different doctor?"
                
        except Exception as e:
            return "What date would work best for your appointment?"
    
    def _handle_time_selection(self, user_input: str, patient_info: Dict, appointment_info: Dict) -> str:
        """Handle time slot selection process."""
        try:
            # Parse time preference from user input
            time_parsing_prompt = f"""Extract time preference from user message: "{user_input}"

Look for:
- Specific times (9:00 AM, 2:30 PM, etc.)
- Time slot numbers (slot 1, option 2, etc.)
- Time preferences (morning, afternoon, etc.)

Return the selection clearly."""
            
            response = self.llm.invoke(time_parsing_prompt)
            time_preference = response.content.strip()
            
            # Get available slots for the selected date
            doctor_id = appointment_info.get('doctor_id')
            selected_date = appointment_info.get('preferred_date')
            duration = 30 if patient_info.get('is_returning', False) else 60
            
            if selected_date:
                appointment_date = datetime.strptime(selected_date, '%Y-%m-%d')
                slots = self.scheduler.get_available_slots(doctor_id, appointment_date, duration)
                
                # Try to match user's time preference
                selected_slot = None
                
                # Check if user selected by number
                if "1" in time_preference or "first" in time_preference.lower():
                    selected_slot = slots[0] if slots else None
                elif "2" in time_preference or "second" in time_preference.lower():
                    selected_slot = slots[1] if len(slots) > 1 else None
                elif "3" in time_preference or "third" in time_preference.lower():
                    selected_slot = slots[2] if len(slots) > 2 else None
                
                if selected_slot:
                    doctor = self.doctor_db.get_doctor_by_name(appointment_info.get('doctor_name', ''))
                    
                    return f"""Perfect! I have your appointment scheduled:

📅 **Appointment Confirmation**
- **Patient**: {patient_info.get('first_name', '')} {patient_info.get('last_name', '')}
- **Doctor**: {doctor['name'] if doctor else 'Selected Doctor'}
- **Date**: {appointment_date.strftime('%A, %B %d, %Y')}
- **Time**: {selected_slot['display_time']}
- **Duration**: {duration} minutes
- **Location**: {doctor['location'] if doctor else 'Main Office'}
- **Type**: {'Follow-up' if patient_info.get('is_returning', False) else 'New Patient'} Appointment

Before I finalize this appointment, I need to collect your insurance information. This will help us verify your coverage and ensure a smooth check-in process.

Could you please provide:
1. Your insurance company name
2. Your member ID number
3. Your group number (if you have one)"""
                
                else:
                    # Show available slots again
                    slot_list = []
                    for i, slot in enumerate(slots):
                        slot_list.append(f"{i+1}. {slot['display_time']}")
                    
                    return f"""Please select from these available time slots:

{chr(10).join(slot_list)}

Just tell me the number (1, 2, 3, etc.) or the specific time you prefer."""
            
            return "I need to know which date you selected first before we can choose a time."
            
        except Exception as e:
            return "Which time slot would you prefer? Please let me know the number or specific time."
    
    def _handle_appointment_confirmation(self, user_input: str, patient_info: Dict, appointment_info: Dict) -> str:
        """Handle appointment confirmation."""
        return "Appointment confirmed! Processing final details..."
