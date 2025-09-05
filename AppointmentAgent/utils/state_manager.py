import streamlit as st
from typing import Dict, Any, Optional
import json
from datetime import datetime

class SessionConversationState:
    """Manages conversation state throughout the booking process."""
    
    def __init__(self):
        if 'conversation_data' not in st.session_state:
            st.session_state.conversation_data = {
                'step': 'greeting',
                'patient_info': {},
                'appointment_info': {},
                'insurance_info': {},
                'messages': [],
                'booking_complete': False,
                'appointment_id': None
            }
    
    @property
    def state(self) -> Dict[str, Any]:
        return st.session_state.conversation_data
    
    def update_patient_info(self, **kwargs):
        """Update patient information."""
        self.state['patient_info'].update(kwargs)
    
    def update_appointment_info(self, **kwargs):
        """Update appointment information."""
        self.state['appointment_info'].update(kwargs)
    
    def update_insurance_info(self, **kwargs):
        """Update insurance information."""
        self.state['insurance_info'].update(kwargs)
    
    def set_step(self, step: str):
        """Set current conversation step."""
        self.state['step'] = step
    
    def add_message(self, role: str, content: str):
        """Add message to conversation history."""
        self.state['messages'].append({
            'role': role,
            'content': content,
            'timestamp': datetime.now().isoformat()
        })
    
    def get_current_step(self) -> str:
        """Get current conversation step."""
        return self.state.get('step', 'greeting')
    
    def is_patient_returning(self) -> bool:
        """Check if patient is returning based on lookup results."""
        return self.state.get('patient_info', {}).get('is_returning', False)
    
    def get_appointment_duration(self) -> int:
        """Get appointment duration based on patient type."""
        from config import NEW_PATIENT_DURATION, RETURNING_PATIENT_DURATION
        return RETURNING_PATIENT_DURATION if self.is_patient_returning() else NEW_PATIENT_DURATION
    
    def reset(self):
        """Reset conversation state."""
        st.session_state.conversation_data = {
            'step': 'greeting',
            'patient_info': {},
            'appointment_info': {},
            'insurance_info': {},
            'messages': [],
            'booking_complete': False,
            'appointment_id': None
        }
    
    def to_dict(self) -> dict:
        """Export state as dictionary."""
        return self.state.copy()
    
    def get_summary(self) -> str:
        """Get conversation summary for export."""
        summary = {
            'patient_info': self.state['patient_info'],
            'appointment_info': self.state['appointment_info'],
            'insurance_info': self.state['insurance_info'],
            'appointment_id': self.state['appointment_id'],
            'timestamp': datetime.now().isoformat()
        }
        return json.dumps(summary, indent=2)
