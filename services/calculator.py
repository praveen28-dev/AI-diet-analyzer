"""
Calculator service for diet-related calculations.

This module provides functions for calculating BMI, BMR, TDEE, calorie targets,
and macro nutrient distributions. All calculations follow standard formulas and
include proper error handling.
"""

from models.diet_profile import DietProfile
from config import ACTIVITY_MULTIPLIERS, GOAL_CALORIE_ADJUSTMENTS


class CalculationError(Exception):
    """Raised when a calculation fails due to invalid inputs."""
    pass


def calculate_bmi(weight_kg: float, height_cm: float) -> tuple[float, str]:
    """Calculate BMI and category.
    
    Args:
        weight_kg: Weight in kilograms
        height_cm: Height in centimeters
        
    Returns:
        Tuple of (bmi_value, bmi_category)
        bmi_category is one of: "Underweight", "Normal", "Overweight", "Obese"
        
    Raises:
        CalculationError: If height_cm <= 0
        
    Formula:
        BMI = weight_kg / (height_m ^ 2)
        Categories: <18.5, <25, <30, >=30
    """
    if height_cm <= 0:
        raise CalculationError(f"Height must be greater than 0, got {height_cm} cm")
    
    # Convert height to meters
    height_m = height_cm / 100.0
    
    # Calculate BMI
    bmi = weight_kg / (height_m ** 2)
    
    # Determine category
    if bmi < 18.5:
        category = "Underweight"
    elif bmi < 25:
        category = "Normal"
    elif bmi < 30:
        category = "Overweight"
    else:
        category = "Obese"
    
    return bmi, category


def calculate_bmr(profile: DietProfile) -> float:
    """Calculate Basal Metabolic Rate using Mifflin-St Jeor equation.
    
    Args:
        profile: User diet profile
        
    Returns:
        BMR in calories per day
        
    Formula (Male):
        BMR = 10 * weight_kg + 6.25 * height_cm - 5 * age + 5
        
    Formula (Female):
        BMR = 10 * weight_kg + 6.25 * height_cm - 5 * age - 161
    """
    # Base calculation (common for both genders)
    bmr = 10 * profile.weight_kg + 6.25 * profile.height_cm - 5 * profile.age
    
    # Gender-specific adjustment
    if profile.gender == "Male":
        bmr += 5
    else:  # Female
        bmr -= 161
    
    return bmr


def calculate_tdee(profile: DietProfile) -> float:
    """Calculate Total Daily Energy Expenditure.
    
    Args:
        profile: User diet profile
        
    Returns:
        TDEE in calories per day
        
    Formula:
        TDEE = BMR * activity_multiplier
        Uses ACTIVITY_MULTIPLIERS from config
    """
    bmr = calculate_bmr(profile)
    activity_multiplier = ACTIVITY_MULTIPLIERS[profile.activity_level]
    tdee = bmr * activity_multiplier
    
    return tdee


def calculate_calorie_target(profile: DietProfile) -> float:
    """Calculate target calories based on goal.
    
    Args:
        profile: User diet profile
        
    Returns:
        Target calories per day (minimum 1200)
        
    Formula:
        target = TDEE + GOAL_CALORIE_ADJUSTMENTS[goal]
        target = max(1200, target)
    """
    tdee = calculate_tdee(profile)
    goal_adjustment = GOAL_CALORIE_ADJUSTMENTS[profile.goal]
    target = tdee + goal_adjustment
    
    # Ensure minimum of 1200 calories
    return max(1200, target)


def calculate_macros(profile: DietProfile, calorie_target: float) -> dict[str, float]:
    """Calculate macro nutrient targets.
    
    Args:
        profile: User diet profile
        calorie_target: Target daily calories
        
    Returns:
        Dictionary with keys: protein_g, fat_g, carbs_g
        
    Formula:
        Protein: 2.0 * weight_kg for muscle gain, 1.6 * weight_kg otherwise
        Fat: 28% of calories / 9
        Carbs: (remaining calories) / 4
    """
    # Calculate protein target
    if profile.goal == "Muscle gain":
        protein_g = 2.0 * profile.weight_kg
    else:
        protein_g = 1.6 * profile.weight_kg
    
    # Calculate fat target (28% of calories, 9 cal/g)
    fat_calories = calorie_target * 0.28
    fat_g = fat_calories / 9
    
    # Calculate carbs from remaining calories (4 cal/g)
    protein_calories = protein_g * 4
    remaining_calories = calorie_target - protein_calories - fat_calories
    carbs_g = remaining_calories / 4
    
    return {
        "protein_g": protein_g,
        "fat_g": fat_g,
        "carbs_g": carbs_g
    }
