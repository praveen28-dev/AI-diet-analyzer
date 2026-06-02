"""
Unit tests for MealPlan model.

Tests the MealPlanDict type, create_empty_meal_plan, and merge_meal_plans
functionality.
"""

import pytest
from models.meal_plan import MealPlanDict, create_empty_meal_plan, merge_meal_plans


class TestCreateEmptyMealPlan:
    """Tests for create_empty_meal_plan function."""
    
    def test_creates_dict_with_all_fields(self):
        """Test that create_empty_meal_plan returns a dict with all required fields."""
        result = create_empty_meal_plan()
        
        # Verify all fields exist
        assert "summary" in result
        assert "calorie_target" in result
        assert "macro_breakdown" in result
        assert "meal_plan" in result
        assert "meal_timing" in result
        assert "grocery_list" in result
        assert "hydration" in result
        assert "warnings" in result
        assert "habit_tips" in result
        assert "practical_swaps" in result
        assert "shopping_notes" in result
        assert "daily_habits" in result
    
    def test_initializes_string_fields_as_empty_strings(self):
        """Test that string fields are initialized as empty strings."""
        result = create_empty_meal_plan()
        
        assert result["summary"] == ""
        assert result["hydration"] == ""
    
    def test_initializes_numeric_fields_as_zero(self):
        """Test that numeric fields are initialized as 0.0."""
        result = create_empty_meal_plan()
        
        assert result["calorie_target"] == 0.0
    
    def test_initializes_dict_fields_as_empty_dicts(self):
        """Test that dictionary fields are initialized as empty dicts."""
        result = create_empty_meal_plan()
        
        assert result["macro_breakdown"] == {}
    
    def test_initializes_list_fields_as_empty_lists(self):
        """Test that list fields are initialized as empty lists."""
        result = create_empty_meal_plan()
        
        assert result["meal_plan"] == []
        assert result["meal_timing"] == []
        assert result["grocery_list"] == []
        assert result["warnings"] == []
        assert result["habit_tips"] == []
        assert result["practical_swaps"] == []
        assert result["shopping_notes"] == []
        assert result["daily_habits"] == []
    
    def test_returns_mealplandict_type(self):
        """Test that the return type is compatible with MealPlanDict."""
        result = create_empty_meal_plan()
        
        # Should be able to assign to MealPlanDict type
        meal_plan: MealPlanDict = result
        assert isinstance(meal_plan, dict)


class TestMergeMealPlans:
    """Tests for merge_meal_plans function."""
    
    def test_override_takes_precedence_for_non_empty_strings(self):
        """Test that override values take precedence for non-empty string fields."""
        base = create_empty_meal_plan()
        base["summary"] = "Base summary"
        base["hydration"] = "Base hydration"
        
        override = create_empty_meal_plan()
        override["summary"] = "Override summary"
        override["hydration"] = "Override hydration"
        
        result = merge_meal_plans(base, override)
        
        assert result["summary"] == "Override summary"
        assert result["hydration"] == "Override hydration"
    
    def test_base_used_when_override_is_empty_string(self):
        """Test that base values are used when override has empty strings."""
        base = create_empty_meal_plan()
        base["summary"] = "Base summary"
        base["hydration"] = "Base hydration"
        
        override = create_empty_meal_plan()
        override["summary"] = ""
        override["hydration"] = ""
        
        result = merge_meal_plans(base, override)
        
        assert result["summary"] == "Base summary"
        assert result["hydration"] == "Base hydration"
    
    def test_override_takes_precedence_for_non_zero_calorie_target(self):
        """Test that override calorie_target takes precedence when non-zero."""
        base = create_empty_meal_plan()
        base["calorie_target"] = 2000.0
        
        override = create_empty_meal_plan()
        override["calorie_target"] = 2500.0
        
        result = merge_meal_plans(base, override)
        
        assert result["calorie_target"] == 2500.0
    
    def test_base_used_when_override_calorie_target_is_zero(self):
        """Test that base calorie_target is used when override is 0.0."""
        base = create_empty_meal_plan()
        base["calorie_target"] = 2000.0
        
        override = create_empty_meal_plan()
        override["calorie_target"] = 0.0
        
        result = merge_meal_plans(base, override)
        
        assert result["calorie_target"] == 2000.0
    
    def test_override_takes_precedence_for_non_empty_dicts(self):
        """Test that override dictionary fields take precedence when non-empty."""
        base = create_empty_meal_plan()
        base["macro_breakdown"] = {"protein_g": 100.0, "fat_g": 50.0, "carbs_g": 200.0}
        
        override = create_empty_meal_plan()
        override["macro_breakdown"] = {"protein_g": 120.0, "fat_g": 60.0, "carbs_g": 220.0}
        
        result = merge_meal_plans(base, override)
        
        assert result["macro_breakdown"] == {"protein_g": 120.0, "fat_g": 60.0, "carbs_g": 220.0}
    
    def test_base_used_when_override_dict_is_empty(self):
        """Test that base dictionary is used when override is empty."""
        base = create_empty_meal_plan()
        base["macro_breakdown"] = {"protein_g": 100.0, "fat_g": 50.0, "carbs_g": 200.0}
        
        override = create_empty_meal_plan()
        override["macro_breakdown"] = {}
        
        result = merge_meal_plans(base, override)
        
        assert result["macro_breakdown"] == {"protein_g": 100.0, "fat_g": 50.0, "carbs_g": 200.0}
    
    def test_override_takes_precedence_for_non_empty_lists(self):
        """Test that override list fields take precedence when non-empty."""
        base = create_empty_meal_plan()
        base["grocery_list"] = ["eggs", "chicken", "rice"]
        base["warnings"] = ["Base warning"]
        
        override = create_empty_meal_plan()
        override["grocery_list"] = ["fish", "quinoa", "vegetables"]
        override["warnings"] = ["Override warning"]
        
        result = merge_meal_plans(base, override)
        
        assert result["grocery_list"] == ["fish", "quinoa", "vegetables"]
        assert result["warnings"] == ["Override warning"]
    
    def test_base_used_when_override_list_is_empty(self):
        """Test that base list is used when override is empty."""
        base = create_empty_meal_plan()
        base["grocery_list"] = ["eggs", "chicken", "rice"]
        base["habit_tips"] = ["Tip 1", "Tip 2"]
        
        override = create_empty_meal_plan()
        override["grocery_list"] = []
        override["habit_tips"] = []
        
        result = merge_meal_plans(base, override)
        
        assert result["grocery_list"] == ["eggs", "chicken", "rice"]
        assert result["habit_tips"] == ["Tip 1", "Tip 2"]
    
    def test_merge_all_list_fields(self):
        """Test merging all list fields in meal plan."""
        base = create_empty_meal_plan()
        base["meal_plan"] = [{"meal": "Breakfast", "items": "Oats"}]
        base["meal_timing"] = [{"meal": "Breakfast", "time": "08:00 AM"}]
        base["grocery_list"] = ["oats"]
        base["warnings"] = ["warning1"]
        base["habit_tips"] = ["tip1"]
        base["practical_swaps"] = ["swap1"]
        base["shopping_notes"] = ["note1"]
        base["daily_habits"] = ["habit1"]
        
        override = create_empty_meal_plan()
        override["meal_plan"] = [{"meal": "Breakfast", "items": "Eggs"}]
        override["meal_timing"] = [{"meal": "Breakfast", "time": "07:00 AM"}]
        override["grocery_list"] = ["eggs"]
        override["warnings"] = ["warning2"]
        override["habit_tips"] = ["tip2"]
        override["practical_swaps"] = ["swap2"]
        override["shopping_notes"] = ["note2"]
        override["daily_habits"] = ["habit2"]
        
        result = merge_meal_plans(base, override)
        
        assert result["meal_plan"] == [{"meal": "Breakfast", "items": "Eggs"}]
        assert result["meal_timing"] == [{"meal": "Breakfast", "time": "07:00 AM"}]
        assert result["grocery_list"] == ["eggs"]
        assert result["warnings"] == ["warning2"]
        assert result["habit_tips"] == ["tip2"]
        assert result["practical_swaps"] == ["swap2"]
        assert result["shopping_notes"] == ["note2"]
        assert result["daily_habits"] == ["habit2"]
    
    def test_merge_with_both_empty_returns_empty(self):
        """Test that merging two empty meal plans returns empty meal plan."""
        base = create_empty_meal_plan()
        override = create_empty_meal_plan()
        
        result = merge_meal_plans(base, override)
        
        assert result["summary"] == ""
        assert result["calorie_target"] == 0.0
        assert result["macro_breakdown"] == {}
        assert result["meal_plan"] == []
        assert result["meal_timing"] == []
        assert result["grocery_list"] == []
        assert result["hydration"] == ""
        assert result["warnings"] == []
        assert result["habit_tips"] == []
        assert result["practical_swaps"] == []
        assert result["shopping_notes"] == []
        assert result["daily_habits"] == []
    
    def test_merge_partial_override(self):
        """Test merging where override has only some fields populated."""
        base = create_empty_meal_plan()
        base["summary"] = "Base summary"
        base["calorie_target"] = 2000.0
        base["hydration"] = "Base hydration"
        base["grocery_list"] = ["base item"]
        
        override = create_empty_meal_plan()
        override["summary"] = "Override summary"
        # calorie_target stays 0.0 (empty)
        # hydration stays empty
        override["grocery_list"] = ["override item"]
        
        result = merge_meal_plans(base, override)
        
        assert result["summary"] == "Override summary"
        assert result["calorie_target"] == 2000.0  # Base used
        assert result["hydration"] == "Base hydration"  # Base used
        assert result["grocery_list"] == ["override item"]
    
    def test_merge_complete_meal_plan(self):
        """Test merging a complete meal plan with all fields populated."""
        base = create_empty_meal_plan()
        base["summary"] = "Base plan for weight loss"
        base["calorie_target"] = 1800.0
        base["macro_breakdown"] = {"protein_g": 90.0, "fat_g": 50.0, "carbs_g": 180.0}
        base["meal_plan"] = [
            {"meal": "Breakfast", "items": "Oatmeal with fruits"},
            {"meal": "Lunch", "items": "Grilled chicken salad"},
        ]
        base["meal_timing"] = [
            {"meal": "Breakfast", "time": "08:00 AM"},
            {"meal": "Lunch", "time": "01:00 PM"},
        ]
        base["grocery_list"] = ["oats", "fruits", "chicken", "vegetables"]
        base["hydration"] = "Drink 2.5 liters per day"
        base["warnings"] = ["Consult doctor before starting"]
        base["habit_tips"] = ["Eat slowly", "Stop eating when 80% full"]
        base["practical_swaps"] = ["Swap white rice for brown rice"]
        base["shopping_notes"] = ["Buy organic when possible"]
        base["daily_habits"] = ["Drink water before meals"]
        
        override = create_empty_meal_plan()
        override["calorie_target"] = 2000.0  # Only override calorie target
        
        result = merge_meal_plans(base, override)
        
        # Override field changed
        assert result["calorie_target"] == 2000.0
        
        # All other fields from base preserved
        assert result["summary"] == "Base plan for weight loss"
        assert result["macro_breakdown"] == {"protein_g": 90.0, "fat_g": 50.0, "carbs_g": 180.0}
        assert len(result["meal_plan"]) == 2
        assert len(result["meal_timing"]) == 2
        assert len(result["grocery_list"]) == 4
        assert result["hydration"] == "Drink 2.5 liters per day"
        assert len(result["warnings"]) == 1
        assert len(result["habit_tips"]) == 2
        assert len(result["practical_swaps"]) == 1
        assert len(result["shopping_notes"]) == 1
        assert len(result["daily_habits"]) == 1
    
    def test_merge_does_not_modify_input_plans(self):
        """Test that merge_meal_plans does not modify input arguments."""
        base = create_empty_meal_plan()
        base["summary"] = "Base summary"
        base["calorie_target"] = 2000.0
        
        override = create_empty_meal_plan()
        override["summary"] = "Override summary"
        
        # Store original values
        base_summary_before = base["summary"]
        base_calorie_before = base["calorie_target"]
        override_summary_before = override["summary"]
        
        result = merge_meal_plans(base, override)
        
        # Verify inputs unchanged
        assert base["summary"] == base_summary_before
        assert base["calorie_target"] == base_calorie_before
        assert override["summary"] == override_summary_before
        
        # Verify result is correct
        assert result["summary"] == "Override summary"
        assert result["calorie_target"] == 2000.0


class TestMealPlanDictType:
    """Tests for MealPlanDict TypedDict."""
    
    def test_can_create_full_meal_plan_dict(self):
        """Test that a full MealPlanDict can be created with all fields."""
        meal_plan: MealPlanDict = {
            "summary": "Test summary",
            "calorie_target": 2000.0,
            "macro_breakdown": {"protein_g": 100.0, "fat_g": 50.0, "carbs_g": 200.0},
            "meal_plan": [{"meal": "Breakfast", "items": "Eggs"}],
            "meal_timing": [{"meal": "Breakfast", "time": "08:00 AM"}],
            "grocery_list": ["eggs", "bread"],
            "hydration": "2 liters",
            "warnings": ["Test warning"],
            "habit_tips": ["Test tip"],
            "practical_swaps": ["Test swap"],
            "shopping_notes": ["Test note"],
            "daily_habits": ["Test habit"]
        }
        
        assert meal_plan["summary"] == "Test summary"
        assert meal_plan["calorie_target"] == 2000.0
        assert "protein_g" in meal_plan["macro_breakdown"]
        assert len(meal_plan["grocery_list"]) == 2
    
    def test_can_create_partial_meal_plan_dict(self):
        """Test that a partial MealPlanDict can be created (total=False)."""
        # Since total=False, we can create with only some fields
        meal_plan: MealPlanDict = {
            "summary": "Test summary",
            "calorie_target": 2000.0
        }
        
        assert meal_plan["summary"] == "Test summary"
        assert meal_plan["calorie_target"] == 2000.0


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
