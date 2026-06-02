"""
Meal Plan data model.

This module defines the MealPlan structure and utility functions for creating
and manipulating meal plans.
"""

from typing import TypedDict, List, Dict, Any


class MealPlanDict(TypedDict, total=False):
    """Type definition for meal plan dictionary structure.
    
    All fields are optional (total=False) to allow partial meal plans
    that can be merged or filled in incrementally.
    
    Attributes:
        summary: Overview of the meal plan
        calorie_target: Target daily calories
        macro_breakdown: Dictionary with protein_g, fat_g, carbs_g keys
        meal_plan: List of meal dictionaries with meal and items keys
        meal_timing: List of timing dictionaries with meal and time keys
        grocery_list: List of grocery items needed
        hydration: Hydration guidance
        warnings: List of warnings or precautions
        habit_tips: List of habit building tips
        practical_swaps: List of practical food swap suggestions
        shopping_notes: List of shopping guidance notes
        daily_habits: List of daily habit suggestions
    """
    summary: str
    calorie_target: float
    macro_breakdown: Dict[str, float]
    meal_plan: List[Dict[str, str]]
    meal_timing: List[Dict[str, str]]
    grocery_list: List[str]
    hydration: str
    warnings: List[str]
    habit_tips: List[str]
    practical_swaps: List[str]
    shopping_notes: List[str]
    daily_habits: List[str]


def create_empty_meal_plan() -> MealPlanDict:
    """Create an empty meal plan with all fields initialized.
    
    Returns:
        MealPlanDict with all fields set to empty values
        (empty lists for list fields, empty strings for string fields,
        0.0 for numeric fields, empty dict for macro_breakdown)
    """
    return MealPlanDict(
        summary="",
        calorie_target=0.0,
        macro_breakdown={},
        meal_plan=[],
        meal_timing=[],
        grocery_list=[],
        hydration="",
        warnings=[],
        habit_tips=[],
        practical_swaps=[],
        shopping_notes=[],
        daily_habits=[]
    )


def merge_meal_plans(base: MealPlanDict, override: MealPlanDict) -> MealPlanDict:
    """Merge two meal plans, with override taking precedence.
    
    For each field:
    - If the field exists in override and is non-empty, use it
    - Otherwise, use the value from base
    - Empty values are: empty strings, empty lists, empty dicts, 0.0
    
    Args:
        base: Base meal plan (provides defaults)
        override: Override meal plan (takes precedence)
        
    Returns:
        Merged meal plan dictionary
    """
    result = MealPlanDict()
    
    # Merge each field, preferring override if non-empty
    result["summary"] = override.get("summary", "") or base.get("summary", "")
    
    # Use override calorie_target if present and non-zero
    override_cal = override.get("calorie_target", 0.0)
    base_cal = base.get("calorie_target", 0.0)
    result["calorie_target"] = override_cal if override_cal > 0.0 else base_cal
    
    result["macro_breakdown"] = (
        override.get("macro_breakdown", {}) 
        if override.get("macro_breakdown", {}) 
        else base.get("macro_breakdown", {})
    )
    
    result["meal_plan"] = (
        override.get("meal_plan", []) 
        if override.get("meal_plan", []) 
        else base.get("meal_plan", [])
    )
    
    result["meal_timing"] = (
        override.get("meal_timing", []) 
        if override.get("meal_timing", []) 
        else base.get("meal_timing", [])
    )
    
    result["grocery_list"] = (
        override.get("grocery_list", []) 
        if override.get("grocery_list", []) 
        else base.get("grocery_list", [])
    )
    
    result["hydration"] = override.get("hydration", "") or base.get("hydration", "")
    
    result["warnings"] = (
        override.get("warnings", []) 
        if override.get("warnings", []) 
        else base.get("warnings", [])
    )
    
    result["habit_tips"] = (
        override.get("habit_tips", []) 
        if override.get("habit_tips", []) 
        else base.get("habit_tips", [])
    )
    
    result["practical_swaps"] = (
        override.get("practical_swaps", []) 
        if override.get("practical_swaps", []) 
        else base.get("practical_swaps", [])
    )
    
    result["shopping_notes"] = (
        override.get("shopping_notes", []) 
        if override.get("shopping_notes", []) 
        else base.get("shopping_notes", [])
    )
    
    result["daily_habits"] = (
        override.get("daily_habits", []) 
        if override.get("daily_habits", []) 
        else base.get("daily_habits", [])
    )
    
    return result
