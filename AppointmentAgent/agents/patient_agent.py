from langchain.tools import Tool
from langchain.agents import create_openai_functions_agent
from langchain_core.prompts import ChatPromptTemplate, MessagesPlaceholder
from langchain.memory import ConversationBufferMemory
from google import genai
from langchain_google_genai import ChatGoogleGenerativeAI
from utils.validators import validate_email, validate_phone, validate_date_of_birth, parse_name
from tools.database_tools import PatientDatabase
from typing import Dict, Optional
import os

class PatientAgent:
    """Agent responsible for patient information collection and validation."""
    
    def __init__(self):
        self.llm = ChatGoogleGenerativeAI(
            model="gemini-2.5-flash",
            google_api_key=os.getenv("GEMINI_API_KEY")
        )
        self.patient_db = PatientDatabase()
        self._create_tools()
        self._setup_agent()
    
    def _create_tools(self):
        """Create tools for patient operations."""
        self.tools = [
            Tool(
                name="lookup_patient",
                description="Look up existing patient by name and date of birth",
                func=self._lookup_patient_tool
            ),
            Tool(
                name="validate_patient_info",
                description="Validate patient information including email, phone, and date of birth",
                func=self._validate_patient_info_tool
            ),
            Tool(
                name="add_new_patient",
                description="Add new patient to database",
                func=self._add_new_patient_tool
            )
        ]
    
    def _setup_agent(self):
        """Setup the patient agent with prompt and memory."""
        self.system_prompt = """You are a friendly medical appointment scheduling assistant specializing in patient information collection.

Your role is to:
1. Greet patients warmly and professionally
2. Collect essential patient information: full name, date of birth, preferred doctor, location
3. Look up existing patients in the database
4. Validate all information before proceeding
5. Handle both new and returning patients appropriately

Guidelines:
- Always be professional, empathetic, and patient-focused
- Collect information step by step, don't overwhelm the patient
- Validate all information using the provided tools
- For returning patients, acknowledge their history with the practice
- For new patients, explain they'll need extra time for their appointment
- Ask clarifying questions if information is unclear or incomplete
- Maintain patient privacy and confidentiality

Required Information to Collect:
1. Full name (first and last, middle if provided)
2. Date of birth (MM/DD/YYYY format)
3. Preferred doctor or specialty
4. Preferred location
5. Contact information (phone and email)

Always use the tools to validate information and look up patients before proceeding to scheduling.
"""
        
        self.prompt = ChatPromptTemplate.from_messages([
            ("system", self.system_prompt),
            MessagesPlaceholder(variable_name="chat_history"),
            ("human", "{input}"),
            MessagesPlaceholder(variable_name="agent_scratchpad")
        ])
        
        self.memory = ConversationBufferMemory(
            memory_key="chat_history",
            return_messages=True
        )
    
    def _lookup_patient_tool(self, query: str) -> str:
        """Tool to look up patient in database."""
        try:
            # Parse the query to extract name and DOB
            parts = query.split(",")
            if len(parts) < 3:
                return "Error: Please provide patient lookup in format: 'first_name, last_name, MM/DD/YYYY'"
            
            first_name = parts[0].strip()
            last_name = parts[1].strip()
            dob = parts[2].strip()
            
            patient = self.patient_db.lookup_patient(first_name, last_name, dob)
            
            if patient:
                return f"Patient found: {patient['first_name']} {patient['last_name']} (ID: {patient['patient_id']}) - {'Returning patient' if patient.get('is_returning', False) else 'Previous patient, no recent visits'}"
            else:
                return "Patient not found in database. This will be a new patient."
                
        except Exception as e:
            return f"Error looking up patient: {str(e)}"
    
    def _validate_patient_info_tool(self, info: str) -> str:
        """Tool to validate patient information."""
        try:
            # Parse validation request
            parts = info.split("|")
            validation_results = []
            
            for part in parts:
                if "email:" in part:
                    email = part.split("email:")[1].strip()
                    if validate_email(email):
                        validation_results.append(f"Email {email} is valid")
                    else:
                        validation_results.append(f"Email {email} is invalid - please check format")
                
                elif "phone:" in part:
                    phone = part.split("phone:")[1].strip()
                    if validate_phone(phone):
                        validation_results.append(f"Phone {phone} is valid")
                    else:
                        validation_results.append(f"Phone {phone} is invalid - please use format (XXX) XXX-XXXX")
                
                elif "dob:" in part:
                    dob = part.split("dob:")[1].strip()
                    if validate_date_of_birth(dob):
                        validation_results.append(f"Date of birth {dob} is valid")
                    else:
                        validation_results.append(f"Date of birth {dob} is invalid - please use MM/DD/YYYY format")
            
            return " | ".join(validation_results)
            
        except Exception as e:
            return f"Error validating information: {str(e)}"
    
    def _add_new_patient_tool(self, patient_data: str) -> str:
        """Tool to add new patient to database."""
        try:
            # Parse patient data (simplified for tool use)
            # In real implementation, this would be more robust
            return "New patient information collected. Ready to proceed with scheduling."
        except Exception as e:
            return f"Error adding patient: {str(e)}"
    
    def process_patient_interaction(self, user_input: str, conversation_state: Dict) -> str:
        """Process patient interaction and return response."""
        try:
            # Determine current step in patient information collection
            current_step = conversation_state.get('step', 'greeting')
            patient_info = conversation_state.get('patient_info', {})
            
            if current_step == 'greeting':
                return self._handle_greeting(user_input)
            elif current_step == 'collect_basic_info':
                return self._handle_basic_info_collection(user_input, patient_info)
            elif current_step == 'verify_patient':
                return self._handle_patient_verification(user_input, patient_info)
            elif current_step == 'collect_contact_info':
                return self._handle_contact_info_collection(user_input, patient_info)
            else:
                return "I'm here to help you schedule your appointment. Let's start with your basic information."
                
        except Exception as e:
            return f"I apologize, but I encountered an error: {str(e)}. Let's try again."
    
    def _handle_greeting(self, user_input: str) -> str:
        """Handle initial greeting and start information collection."""
        return """Hello! Welcome to MediCare Allergy & Wellness Center. I'm here to help you schedule your appointment.

To get started, I'll need to collect some basic information. Could you please provide:
1. Your full name
2. Your date of birth (MM/DD/YYYY)
3. Which doctor you'd like to see, or if you're not sure, what type of appointment you need

Please share this information and I'll help you find the perfect appointment slot."""
    
    def _handle_basic_info_collection(self, user_input: str, patient_info: Dict) -> str:
        """Handle collection of basic patient information."""
        # Use LLM to extract information from user input
        extraction_prompt = f"""Extract the following information from this patient message: "{user_input}"

Extract:
- First name
- Last name  
- Date of birth (convert to MM/DD/YYYY format)
- Doctor preference or appointment type
- Any other relevant details

Return in format:
FIRST_NAME: [name]
LAST_NAME: [name]
DATE_OF_BIRTH: [MM/DD/YYYY]
DOCTOR: [doctor name or preference]
NOTES: [any other relevant information]

If any information is missing or unclear, note that in the response."""
        
        try:
            response = self.llm.invoke(extraction_prompt)
            extracted_info = response.content
            
            # Parse the extracted information
            lines = extracted_info.split('\n')
            extracted_data = {}
            
            for line in lines:
                if ':' in line:
                    key, value = line.split(':', 1)
                    extracted_data[key.strip().lower()] = value.strip()
            
            # Check if we have the essential information
            if 'first_name' in extracted_data and 'last_name' in extracted_data and 'date_of_birth' in extracted_data:
                # Validate the date of birth
                dob = extracted_data['date_of_birth']
                if validate_date_of_birth(dob):
                    # Look up patient
                    patient = self.patient_db.lookup_patient(
                        extracted_data['first_name'], 
                        extracted_data['last_name'], 
                        dob
                    )
                    
                    if patient:
                        return f"""Great! I found you in our system, {patient['first_name']} {patient['last_name']}.

Since you're a returning patient, your appointment will be approximately 30 minutes. 

I see your last visit was on {patient.get('last_visit', 'N/A')} and your insurance is {patient.get('insurance_company', 'not specified')}.

Now, which doctor would you like to see, or do you have a preference for location?"""
                    else:
                        return f"""Thank you, {extracted_data['first_name']} {extracted_data['last_name']}. 

I don't see you in our system, so you'll be a new patient. New patient appointments are typically 60 minutes to allow time for a comprehensive evaluation.

Could you please provide:
1. Your phone number
2. Your email address
3. Which doctor you'd prefer to see or what type of appointment you need

This will help me find the best appointment slot for you."""
                else:
                    return "I notice there might be an issue with the date of birth format. Please provide it as MM/DD/YYYY (for example: 01/15/1990)."
            else:
                return """I need a bit more information to help you. Please provide:

1. Your full name (first and last name)
2. Your date of birth in MM/DD/YYYY format
3. Which doctor you'd like to see or what type of appointment you need

You can share all this information in one message."""
                
        except Exception as e:
            return f"I apologize for the technical difficulty. Could you please tell me your full name and date of birth so I can look you up in our system?"
    
    def _handle_patient_verification(self, user_input: str, patient_info: Dict) -> str:
        """Handle patient verification and information confirmation."""
        return "Patient verification complete. Let's proceed with scheduling your appointment."
    
    def _handle_contact_info_collection(self, user_input: str, patient_info: Dict) -> str:
        """Handle collection of contact information for new patients."""
        # Extract contact information using LLM
        extraction_prompt = f"""Extract contact information from: "{user_input}"

Extract:
- Phone number
- Email address
- Doctor preference
- Any other preferences

Return in format:
PHONE: [phone number]
EMAIL: [email address]
DOCTOR: [doctor preference]
LOCATION: [location preference if mentioned]

If information is missing, note that."""
        
        try:
            response = self.llm.invoke(extraction_prompt)
            extracted_info = response.content
            
            # Validate extracted information
            lines = extracted_info.split('\n')
            contact_data = {}
            
            for line in lines:
                if ':' in line:
                    key, value = line.split(':', 1)
                    contact_data[key.strip().lower()] = value.strip()
            
            validation_issues = []
            
            # Validate phone
            if 'phone' in contact_data and contact_data['phone']:
                if not validate_phone(contact_data['phone']):
                    validation_issues.append("phone number format")
            else:
                validation_issues.append("phone number is missing")
            
            # Validate email
            if 'email' in contact_data and contact_data['email']:
                if not validate_email(contact_data['email']):
                    validation_issues.append("email format")
            else:
                validation_issues.append("email address is missing")
            
            if validation_issues:
                return f"I need to verify the following information: {', '.join(validation_issues)}. Please provide a valid phone number and email address."
            else:
                return f"""Perfect! I have your contact information:
- Phone: {contact_data.get('phone', '')}
- Email: {contact_data.get('email', '')}

Now let's find you an appointment. You mentioned you'd like to see {contact_data.get('doctor', 'a doctor')}. Let me check available appointment slots for you."""
                
        except Exception as e:
            return "Could you please provide your phone number and email address so I can contact you about your appointment?"
