# Overview

This is a medical appointment scheduling AI agent built with Streamlit and LangGraph for MediCare Allergy & Wellness Center. The system automates patient booking, reduces no-shows through intelligent reminder systems, and streamlines clinic operations. It handles both new and returning patients with different appointment durations, integrates with email services for confirmations and reminders, and exports data to Excel for administrative purposes.

# User Preferences

Preferred communication style: Simple, everyday language.

# System Architecture

## Frontend Architecture
- **Streamlit Web Application**: Single-page application with sidebar controls for admin functions
- **Session State Management**: Persistent conversation state throughout the booking process using custom ConversationState class
- **Real-time Chat Interface**: Interactive conversation flow for patient information collection

## Backend Architecture
- **LangGraph Workflow Engine**: Orchestrates the multi-agent conversation flow for appointment scheduling
- **Multi-Agent System**: Three specialized agents handle different aspects:
  - PatientAgent: Collects and validates patient information
  - SchedulerAgent: Manages appointment booking and calendar operations
  - ReminderAgent: Handles automated reminder processing
- **Google Gemini AI Integration**: Uses gemini-2.5-flash model for natural language processing

## Data Storage Solutions
- **CSV-based Database**: File-based storage for patients, doctors, and appointments
- **Synthetic Data Generation**: Automatically creates 50 sample patients on first run
- **Excel Export System**: Generates appointment summaries and daily reports

## Business Logic
- **Smart Scheduling**: 60-minute slots for new patients, 30-minute slots for returning patients
- **Business Hours Management**: Configurable operating hours (9 AM - 5 PM, Monday-Friday)
- **Appointment Validation**: Prevents double-booking and validates time slot availability

## Communication Systems
- **Email Service**: SMTP integration for sending confirmations and reminders
- **PDF Form Generation**: HTML-to-PDF conversion for patient intake forms using WeasyPrint
- **Multi-day Reminder System**: Configurable reminder schedule (7, 3, 1 days before appointment)

# External Dependencies

## AI Services
- **Google Gemini API**: Natural language processing for conversation management
- **LangChain**: Agent framework and tool orchestration
- **LangGraph**: Workflow state management and conversation flow

## Email Services  
- **Gmail SMTP**: Email delivery for confirmations and reminders
- **Email Validator**: Email address validation library

## Document Generation
- **WeasyPrint**: HTML to PDF conversion for intake forms
- **Pandas**: Data manipulation and CSV operations
- **OpenPyXL**: Excel file generation and export

## Web Framework
- **Streamlit**: Web application framework and UI components
- **Python Standard Library**: Core functionality for file operations, datetime handling, and regular expressions

## Development Tools
- **Python-dotenv**: Environment variable management for API keys and configuration