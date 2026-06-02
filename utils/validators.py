"""
Input validation and sanitization module.

This module provides validation functions for user inputs and text sanitization
to ensure data integrity and security. All validators return a tuple of
(is_valid, error_message) for consistent error handling.
"""

import re
from typing import TYPE_CHECKING

from config import (
    MIN_AGE,
    MAX_AGE,
    MIN_WEIGHT_KG,
    MAX_WEIGHT_KG,
    MIN_HEIGHT_CM,
    MAX_HEIGHT_CM,
    MIN_MEALS_PER_DAY,
    MAX_MEALS_PER_DAY,
)

if TYPE_CHECKING:
    from models.diet_profile import DietProfile


def validate_age(age: int) -> tuple[bool, str]:
    """Validate age is within acceptable range.
    
    Args:
        age: User age in years
        
    Returns:
        Tuple of (is_valid, error_message)
        If valid: (True, "")
        If invalid: (False, descriptive error message)
        
    Rules:
        MIN_AGE <= age <= MAX_AGE
    """
    if age < MIN_AGE:
        return False, f"Age must be at least {MIN_AGE} years"
    if age > MAX_AGE:
        return False, f"Age must not exceed {MAX_AGE} years"
    return True, ""


def validate_weight(weight_kg: float) -> tuple[bool, str]:
    """Validate weight is within acceptable range.
    
    Args:
        weight_kg: User weight in kilograms
        
    Returns:
        Tuple of (is_valid, error_message)
        If valid: (True, "")
        If invalid: (False, descriptive error message)
        
    Rules:
        MIN_WEIGHT_KG <= weight_kg <= MAX_WEIGHT_KG
    """
    if weight_kg < MIN_WEIGHT_KG:
        return False, f"Weight must be at least {MIN_WEIGHT_KG} kg"
    if weight_kg > MAX_WEIGHT_KG:
        return False, f"Weight must not exceed {MAX_WEIGHT_KG} kg"
    return True, ""


def validate_height(height_cm: float) -> tuple[bool, str]:
    """Validate height is within acceptable range.
    
    Args:
        height_cm: User height in centimeters
        
    Returns:
        Tuple of (is_valid, error_message)
        If valid: (True, "")
        If invalid: (False, descriptive error message)
        
    Rules:
        MIN_HEIGHT_CM <= height_cm <= MAX_HEIGHT_CM
    """
    if height_cm < MIN_HEIGHT_CM:
        return False, f"Height must be at least {MIN_HEIGHT_CM} cm"
    if height_cm > MAX_HEIGHT_CM:
        return False, f"Height must not exceed {MAX_HEIGHT_CM} cm"
    return True, ""


def validate_meals_per_day(meals: int) -> tuple[bool, str]:
    """Validate meals per day is within acceptable range.
    
    Args:
        meals: Number of meals per day
        
    Returns:
        Tuple of (is_valid, error_message)
        If valid: (True, "")
        If invalid: (False, descriptive error message)
        
    Rules:
        MIN_MEALS_PER_DAY <= meals <= MAX_MEALS_PER_DAY
    """
    if meals < MIN_MEALS_PER_DAY:
        return False, f"Meals per day must be at least {MIN_MEALS_PER_DAY}"
    if meals > MAX_MEALS_PER_DAY:
        return False, f"Meals per day must not exceed {MAX_MEALS_PER_DAY}"
    return True, ""


def sanitize_text_input(text: str) -> str:
    """Sanitize text input to remove dangerous characters.
    
    Args:
        text: Raw user input
        
    Returns:
        Sanitized text with dangerous content removed
        
    Rules:
        - Remove <script> tags and content
        - Remove SQL injection patterns ('; DROP, --, /*, */)
        - Remove control characters except newlines and tabs
        - Limit length to 1000 characters
        
    Implementation:
        Uses regex patterns to remove dangerous content while preserving
        legitimate text input.
    """
    if not text:
        return ""
    
    # Remove <script> tags and their content (case-insensitive)
    text = re.sub(r'<script[^>]*>.*?</script>', '', text, flags=re.IGNORECASE | re.DOTALL)
    
    # Remove other common HTML/XML tags that could be dangerous
    text = re.sub(r'<[^>]+>', '', text)
    
    # Remove SQL injection patterns
    sql_patterns = [
        r"';?\s*DROP\s+",
        r"';?\s*DELETE\s+FROM\s+",
        r"';?\s*INSERT\s+INTO\s+",
        r"';?\s*UPDATE\s+",
        r"--",
        r"/\*",
        r"\*/",
        r";\s*--",
    ]
    for pattern in sql_patterns:
        text = re.sub(pattern, '', text, flags=re.IGNORECASE)
    
    # Remove control characters except newlines (\n) and tabs (\t)
    # Control characters are in the range \x00-\x1F and \x7F-\x9F
    text = re.sub(r'[\x00-\x08\x0B-\x0C\x0E-\x1F\x7F-\x9F]', '', text)
    
    # Limit length to 1000 characters
    if len(text) > 1000:
        text = text[:1000]
    
    return text.strip()


def validate_diet_profile(profile: "DietProfile") -> list[str]:
    """Validate complete diet profile.
    
    Args:
        profile: Diet profile to validate
        
    Returns:
        List of error messages (empty list if valid)
        
    Implementation:
        Calls individual validators for each field and collects all error messages.
        This allows the user to see all validation errors at once.
    """
    errors = []
    
    # Validate age
    age_valid, age_error = validate_age(profile.age)
    if not age_valid:
        errors.append(age_error)
    
    # Validate weight
    weight_valid, weight_error = validate_weight(profile.weight_kg)
    if not weight_valid:
        errors.append(weight_error)
    
    # Validate height
    height_valid, height_error = validate_height(profile.height_cm)
    if not height_valid:
        errors.append(height_error)
    
    # Validate meals per day
    meals_valid, meals_error = validate_meals_per_day(profile.meals_per_day)
    if not meals_valid:
        errors.append(meals_error)
    
    return errors
