import re
from datetime import datetime
from typing import Optional
import email_validator

def validate_email(email: str) -> bool:
    """Validate email address format."""
    try:
        email_validator.validate_email(email)
        return True
    except email_validator.EmailNotValidError:
        return False

def validate_phone(phone: str) -> bool:
    """Validate phone number format."""
    phone_pattern = r'^\+?1?-?\(?\d{3}\)?-?\d{3}-?\d{4}$'
    return bool(re.match(phone_pattern, phone.replace(' ', '')))

def validate_date_of_birth(dob: str) -> bool:
    """Validate date of birth format (MM/DD/YYYY)."""
    try:
        date_obj = datetime.strptime(dob, "%m/%d/%Y")
        # Check if date is not in the future and person is not older than 120 years
        today = datetime.now()
        age = today.year - date_obj.year
        if age > 120 or date_obj > today:
            return False
        return True
    except ValueError:
        return False

def validate_insurance_member_id(member_id: str) -> bool:
    """Validate insurance member ID format."""
    # Basic validation - alphanumeric, 6-20 characters
    return bool(re.match(r'^[A-Za-z0-9]{6,20}$', member_id))

def parse_name(full_name: str) -> dict:
    """Parse full name into first, middle, last components."""
    parts = full_name.strip().split()
    if len(parts) == 1:
        return {"first": parts[0], "middle": "", "last": ""}
    elif len(parts) == 2:
        return {"first": parts[0], "middle": "", "last": parts[1]}
    else:
        return {"first": parts[0], "middle": " ".join(parts[1:-1]), "last": parts[-1]}

def format_phone(phone: str) -> str:
    """Format phone number to standard format."""
    digits = re.sub(r'\D', '', phone)
    if len(digits) == 10:
        return f"({digits[:3]}) {digits[3:6]}-{digits[6:]}"
    elif len(digits) == 11 and digits[0] == '1':
        return f"({digits[1:4]}) {digits[4:7]}-{digits[7:]}"
    return phone
