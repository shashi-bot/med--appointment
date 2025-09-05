import streamlit as st
import os
from datetime import datetime
import pandas as pd
from utils.state_manager import SessionConversationState
from simple_chat_handler import SimpleChatHandler
from tools.database_tools import PatientDatabase, DoctorDatabase
from tools.excel_tools import ExcelExporter
import config

# Page configuration
st.set_page_config(
    page_title="MediCare Allergy & Wellness Center - AI Scheduling Assistant",
    page_icon="🏥",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Initialize session state
if 'chat_handler' not in st.session_state:
    st.session_state.chat_handler = SimpleChatHandler()

if 'conversation_state' not in st.session_state:
    st.session_state.conversation_state = SessionConversationState()

def main():
    """Main application function."""
    st.title("🏥 MediCare Allergy & Wellness Center")
    st.subheader("AI Appointment Scheduling Assistant")
    
    # Sidebar with system information
    with st.sidebar:
        st.header("📋 System Information")
        
        # Display current configuration
        st.info(f"""
        **System Status**: ✅ Online
        **Business Hours**: {config.BUSINESS_START_HOUR}:00 AM - {config.BUSINESS_END_HOUR}:00 PM
        **New Patient Duration**: {config.NEW_PATIENT_DURATION} minutes
        **Returning Patient Duration**: {config.RETURNING_PATIENT_DURATION} minutes
        """)
        
        # Admin controls
        st.header("🔧 Admin Controls")
        
        if st.button("📊 Export Daily Report"):
            export_daily_report()
        
        if st.button("📧 Process Reminders"):
            process_reminders()
        
        if st.button("🔄 Reset Conversation"):
            st.session_state.conversation_state.reset()
            st.rerun()
        
        # Show conversation state
        st.header("📋 Current Session")
        current_step = st.session_state.conversation_state.get_current_step()
        st.write(f"**Current Step**: {current_step.replace('_', ' ').title()}")
        
        patient_info = st.session_state.conversation_state.state.get('patient_info', {})
        if patient_info:
            st.write("**Patient Info**:")
            for key, value in patient_info.items():
                if value:
                    st.write(f"- {key.replace('_', ' ').title()}: {value}")

    # Main chat interface
    st.header("💬 Chat with AI Assistant")
    
    # Display conversation history
    messages = st.session_state.conversation_state.state.get('messages', [])
    
    # Create chat container
    chat_container = st.container()
    
    with chat_container:
        if not messages:
            # Welcome message
            with st.chat_message("assistant"):
                st.markdown("""
                👋 **Welcome to MediCare Allergy & Wellness Center!**
                
                I'm your AI scheduling assistant, here to help you book your appointment quickly and easily.
                
                To get started, please tell me:
                1. Your full name
                2. Your date of birth (MM/DD/YYYY)
                3. Which doctor you'd like to see or what type of appointment you need
                
                You can share all this information in one message, or we can go step by step. How would you like to proceed?
                """)
        
        # Display message history
        for message in messages:
            role = message['role']
            content = message['content']
            
            with st.chat_message(role):
                st.markdown(content)
    
    # Chat input
    if prompt := st.chat_input("Type your message here..."):
        # Add user message to conversation
        st.session_state.conversation_state.add_message("user", prompt)
        
        # Display user message
        with st.chat_message("user"):
            st.markdown(prompt)
        
        # Process with workflow
        with st.chat_message("assistant"):
            with st.spinner("Processing your request..."):
                try:
                    # Get response from simple chat handler
                    response = st.session_state.chat_handler.process_message(
                        prompt, 
                        st.session_state.conversation_state.to_dict()
                    )
                    
                    # Update conversation state
                    if response.get('state_updates'):
                        for key, value in response['state_updates'].items():
                            if key == 'patient_info':
                                st.session_state.conversation_state.update_patient_info(**value)
                            elif key == 'appointment_info':
                                st.session_state.conversation_state.update_appointment_info(**value)
                            elif key == 'insurance_info':
                                st.session_state.conversation_state.update_insurance_info(**value)
                            elif key == 'step':
                                st.session_state.conversation_state.set_step(value)
                            elif key == 'booking_complete' and value:
                                st.session_state.conversation_state.state['booking_complete'] = True
                                st.session_state.conversation_state.state['appointment_id'] = response.get('appointment_id')
                    
                    # Display response
                    st.markdown(response['message'])
                    
                    # Add assistant message to conversation
                    st.session_state.conversation_state.add_message("assistant", response['message'])
                    
                    # Handle special actions
                    if response.get('action') == 'export_appointment':
                        export_appointment_summary(response.get('appointment_data'))
                    elif response.get('action') == 'send_confirmation_email':
                        send_confirmation_email(response.get('appointment_data'))
                    
                except Exception as e:
                    error_message = f"I apologize, but I encountered a technical issue: {str(e)}. Let me try to help you in a different way."
                    st.error(error_message)
                    st.session_state.conversation_state.add_message("assistant", error_message)
        
        # Refresh the page to show new messages
        st.rerun()
    
    # Show appointment summary if booking is complete
    if st.session_state.conversation_state.state.get('booking_complete'):
        show_appointment_summary()

def export_daily_report():
    """Export daily appointment report."""
    try:
        from tools.calendar_tools import AppointmentScheduler
        scheduler = AppointmentScheduler()
        
        today = datetime.now().strftime('%Y-%m-%d')
        
        # Get today's appointments (this would need to be implemented in the scheduler)
        appointments = []  # scheduler.get_appointments_by_date(today)
        
        if appointments:
            exporter = ExcelExporter()
            filename = exporter.export_daily_appointments(today, appointments)
            
            if filename:
                st.success(f"✅ Daily report exported: {filename}")
                
                # Provide download link
                with open(filename, 'rb') as file:
                    st.download_button(
                        label="📥 Download Report",
                        data=file.read(),
                        file_name=filename,
                        mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
                    )
            else:
                st.error("❌ Failed to export daily report")
        else:
            st.info("ℹ️ No appointments found for today")
            
    except Exception as e:
        st.error(f"❌ Error exporting daily report: {str(e)}")

def process_reminders():
    """Process appointment reminders."""
    try:
        from agents.reminder_agent import ReminderAgent
        reminder_agent = ReminderAgent()
        
        with st.spinner("Processing appointment reminders..."):
            results = reminder_agent.process_reminders()
        
        if results['status'] == 'success':
            st.success(f"✅ Reminder processing complete!")
            st.info(f"""
            **Results:**
            - Reminders sent: {results['reminders_sent']}
            - Failed: {results.get('failed', 0)}
            - Skipped: {results.get('skipped', 0)}
            """)
        else:
            st.error(f"❌ Error processing reminders: {results['message']}")
            
    except Exception as e:
        st.error(f"❌ Error processing reminders: {str(e)}")

def export_appointment_summary(appointment_data):
    """Export appointment summary to Excel."""
    try:
        exporter = ExcelExporter()
        filename = exporter.export_appointment_summary(appointment_data)
        
        if filename:
            st.success(f"✅ Appointment summary exported: {filename}")
            
            # Provide download link
            with open(filename, 'rb') as file:
                st.download_button(
                    label="📥 Download Appointment Summary",
                    data=file.read(),
                    file_name=filename,
                    mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
                )
        else:
            st.error("❌ Failed to export appointment summary")
            
    except Exception as e:
        st.error(f"❌ Error exporting appointment summary: {str(e)}")

def send_confirmation_email(appointment_data):
    """Send confirmation email with intake forms."""
    try:
        from tools.email_tools import EmailService
        email_service = EmailService()
        
        patient_email = appointment_data.get('patient_email')
        if not patient_email:
            st.error("❌ Patient email not available for confirmation")
            return
        
        with st.spinner("Sending confirmation email with intake forms..."):
            success = email_service.send_appointment_confirmation(patient_email, appointment_data)
        
        if success:
            st.success("✅ Confirmation email sent successfully!")
            st.info("📧 The patient will receive an email with:")
            st.write("- Appointment confirmation details")
            st.write("- Patient intake form (PDF attachment)")
            st.write("- Pre-visit instructions")
        else:
            st.error("❌ Failed to send confirmation email")
            
    except Exception as e:
        st.error(f"❌ Error sending confirmation email: {str(e)}")

def show_appointment_summary():
    """Show appointment summary card."""
    appointment_id = st.session_state.conversation_state.state.get('appointment_id')
    patient_info = st.session_state.conversation_state.state.get('patient_info', {})
    appointment_info = st.session_state.conversation_state.state.get('appointment_info', {})
    insurance_info = st.session_state.conversation_state.state.get('insurance_info', {})
    
    st.header("📋 Appointment Summary")
    
    col1, col2 = st.columns(2)
    
    with col1:
        st.subheader("👤 Patient Information")
        st.write(f"**Name**: {patient_info.get('first_name', '')} {patient_info.get('last_name', '')}")
        st.write(f"**Date of Birth**: {patient_info.get('date_of_birth', '')}")
        st.write(f"**Email**: {patient_info.get('email', '')}")
        st.write(f"**Phone**: {patient_info.get('phone', '')}")
        st.write(f"**Patient Type**: {'Returning' if patient_info.get('is_returning', False) else 'New'} Patient")
    
    with col2:
        st.subheader("📅 Appointment Details")
        st.write(f"**Appointment ID**: {appointment_id}")
        st.write(f"**Doctor**: {appointment_info.get('doctor_name', '')}")
        st.write(f"**Date**: {appointment_info.get('appointment_date', '')}")
        st.write(f"**Time**: {appointment_info.get('display_time', '')}")
        st.write(f"**Duration**: {appointment_info.get('duration_minutes', '')} minutes")
        st.write(f"**Location**: {appointment_info.get('location', '')}")
    
    if insurance_info:
        st.subheader("🏥 Insurance Information")
        col3, col4 = st.columns(2)
        with col3:
            st.write(f"**Insurance Company**: {insurance_info.get('insurance_company', '')}")
            st.write(f"**Member ID**: {insurance_info.get('member_id', '')}")
        with col4:
            st.write(f"**Group Number**: {insurance_info.get('group_number', '')}")
    
    # Action buttons
    st.subheader("📋 Actions")
    col5, col6, col7 = st.columns(3)
    
    with col5:
        if st.button("📧 Resend Confirmation Email"):
            appointment_data = {
                **patient_info,
                **appointment_info,
                **insurance_info,
                'appointment_id': appointment_id
            }
            send_confirmation_email(appointment_data)
    
    with col6:
        if st.button("📊 Export Summary"):
            appointment_data = {
                **patient_info,
                **appointment_info,
                **insurance_info,
                'appointment_id': appointment_id
            }
            export_appointment_summary(appointment_data)
    
    with col7:
        if st.button("🆕 New Appointment"):
            st.session_state.conversation_state.reset()
            st.rerun()

if __name__ == "__main__":
    # Ensure required directories exist
    os.makedirs("data", exist_ok=True)
    os.makedirs("forms", exist_ok=True)
    
    # Initialize databases
    PatientDatabase()
    DoctorDatabase()
    
    main()
