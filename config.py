"""
Configuration module for AI Diet Analyzer.

This module centralizes all application constants, configuration values,
and environment variable loading. It provides functions for API key management
and .gitignore enforcement to ensure secure credential handling.
"""

import os
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

# ============================================================================
# API Configuration
# ============================================================================

GROQ_API_URL = "https://api.groq.com/openai/v1/chat/completions"
"""Groq API endpoint for chat completions."""

DEFAULT_MODEL = "llama-3.3-70b-versatile"
"""Default model to use for Groq API calls."""

API_TIMEOUT = 90
"""Request timeout in seconds for API calls."""

API_RETRY_COUNT = 3
"""Maximum number of retry attempts for transient API failures."""

API_RETRY_DELAYS = [2, 4, 8]
"""Exponential backoff delays in seconds between retry attempts."""


# ============================================================================
# Calculation Multipliers
# ============================================================================

ACTIVITY_MULTIPLIERS = {
    "Sedentary": 1.2,
    "Lightly active": 1.375,
    "Moderately active": 1.55,
    "Very active": 1.725,
    "Extra active": 1.9,
}
"""Activity level multipliers for TDEE calculation."""

GOAL_CALORIE_ADJUSTMENTS = {
    "Weight loss": -450,
    "Maintain weight": 0,
    "Muscle gain": 300,
}
"""Calorie adjustments based on user goals."""


# ============================================================================
# Validation Ranges
# ============================================================================

MIN_AGE = 10
"""Minimum acceptable age for user profile."""

MAX_AGE = 100
"""Maximum acceptable age for user profile."""

MIN_WEIGHT_KG = 20.0
"""Minimum acceptable weight in kilograms."""

MAX_WEIGHT_KG = 300.0
"""Maximum acceptable weight in kilograms."""

MIN_HEIGHT_CM = 100.0
"""Minimum acceptable height in centimeters."""

MAX_HEIGHT_CM = 250.0
"""Maximum acceptable height in centimeters."""

MIN_MEALS_PER_DAY = 3
"""Minimum number of meals per day."""

MAX_MEALS_PER_DAY = 6
"""Maximum number of meals per day."""


# ============================================================================
# Meal Timing Templates
# ============================================================================

MEAL_TIMING_TEMPLATES = {
    3: [
        ("Breakfast", "08:00 AM"),
        ("Lunch", "01:00 PM"),
        ("Dinner", "07:30 PM")
    ],
    4: [
        ("Breakfast", "08:00 AM"),
        ("Lunch", "12:30 PM"),
        ("Snack", "04:00 PM"),
        ("Dinner", "07:30 PM")
    ],
    5: [
        ("Breakfast", "07:30 AM"),
        ("Mid-morning snack", "10:30 AM"),
        ("Lunch", "01:00 PM"),
        ("Snack", "04:00 PM"),
        ("Dinner", "07:30 PM")
    ],
    6: [
        ("Breakfast", "07:00 AM"),
        ("Snack", "09:30 AM"),
        ("Lunch", "12:30 PM"),
        ("Snack", "03:30 PM"),
        ("Dinner", "07:00 PM"),
        ("Light snack", "09:00 PM")
    ],
}
"""Meal timing templates for different meal frequencies."""


# ============================================================================
# Database Configuration
# ============================================================================

DB_PATH = ".data/meal_history.db"
"""Path to SQLite database for meal plan history."""

HISTORY_DISPLAY_LIMIT = 5
"""Maximum number of historical meal plans to display."""


# ============================================================================
# Export Configuration
# ============================================================================

JSON_INDENT = 2
"""Indentation level for pretty-printed JSON exports."""

PDF_MIN_FONT_SIZE = 10
"""Minimum acceptable font size for PDF generation."""


# ============================================================================
# Helper Functions
# ============================================================================

def load_api_key() -> str:
    """Load Groq API key from environment variables.
    
    Returns:
        API key string (may be empty if not set)
    """
    return os.getenv("GROQ_API_KEY", "")


def ensure_gitignore() -> bool:
    """Verify .env is in .gitignore, add if missing.
    
    Returns:
        True if .env is in .gitignore (or was added), False otherwise
    """
    gitignore_path = ".gitignore"
    env_pattern = ".env"
    
    # Check if .gitignore exists
    if not os.path.exists(gitignore_path):
        # Create .gitignore with .env entry
        try:
            with open(gitignore_path, "w", encoding="utf-8") as f:
                f.write(f"{env_pattern}\n")
            return True
        except IOError:
            return False
    
    # Read .gitignore and check if .env is present
    try:
        with open(gitignore_path, "r", encoding="utf-8") as f:
            content = f.read()
        
        # Check if .env is already in .gitignore
        lines = content.split("\n")
        for line in lines:
            # Strip whitespace and check for exact match or pattern
            stripped = line.strip()
            if stripped == env_pattern or stripped == ".env":
                return True
        
        # .env not found, append it
        with open(gitignore_path, "a", encoding="utf-8") as f:
            # Add newline if file doesn't end with one
            if content and not content.endswith("\n"):
                f.write("\n")
            f.write(f"{env_pattern}\n")
        
        return True
    except IOError:
        return False
