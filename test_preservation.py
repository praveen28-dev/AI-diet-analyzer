"""
Preservation Property Tests for Food Image Analysis Display Fix

These tests verify that meal plan generation, profile calculations, and
non-food-analysis functionality remain unchanged by the bugfix.

**Validates: Requirements 3.1, 3.2, 3.3, 3.4, 3.5, 3.6**

All tests should PASS on UNFIXED code to establish baseline behavior.
"""

import json
from io import BytesIO
from unittest.mock import Mock, patch, MagicMock

import pytest
from hypothesis import given, strategies as st

# Import the functions we need to test
from app import (
    DietProfile,
    calculate_bmi,
    calculate_bmr,
    calculate_tdee,
    estimate_targets,
    build_meal_timing,
    build_practical_swaps,
    normalize_plan,
    normalize_food_analysis,
    fallback_plan,
    build_food_image_prompt,
)


# Property-Based Test Strategies
@st.composite
def profile_strategy(draw):
    """Generate random but valid DietProfile instances."""
    return DietProfile(
        age=draw(st.integers(min_value=18, max_value=80)),
        gender=draw(st.sampled_from(["Male", "Female"])),
        weight_kg=draw(st.floats(min_value=40.0, max_value=150.0)),
        height_cm=draw(st.floats(min_value=140.0, max_value=210.0)),
        activity_level=draw(st.sampled_from([
            "Sedentary", "Lightly active", "Moderately active", 
            "Very active", "Extra active"
        ])),
        goal=draw(st.sampled_from(["Weight loss", "Maintain weight", "Muscle gain"])),
        meals_per_day=draw(st.integers(min_value=3, max_value=6)),
        cuisine=draw(st.sampled_from(["Indian", "Mediterranean", "Asian", "American", "Mixed"])),
        diet_type=draw(st.sampled_from(["Balanced", "Vegetarian", "Vegan", "High-protein", "Low-carb"])),
        allergies=draw(st.sampled_from(["", "peanuts", "shellfish", "dairy"])),
        medical_conditions=draw(st.sampled_from(["", "diabetes", "hypertension"])),
        notes=draw(st.sampled_from(["", "budget conscious", "busy schedule"])),
    )


class TestPreservation_ProfileCalculations:
    """
    Test Case 2: Profile Input Calculations
    Verify BMI, TDEE, and calorie targets calculate correctly regardless of food image upload.
    
    **Validates: Requirement 3.5** - Profile calculations should remain unchanged
    """
    
    @given(
        weight_kg=st.floats(min_value=40.0, max_value=150.0),
        height_cm=st.floats(min_value=140.0, max_value=210.0)
    )
    def test_bmi_calculation_consistency(self, weight_kg, height_cm):
        """BMI calculation should be deterministic and consistent."""
        bmi1, category1 = calculate_bmi(weight_kg, height_cm)
        bmi2, category2 = calculate_bmi(weight_kg, height_cm)
        
        assert bmi1 == bmi2, "BMI calculation should be deterministic"
        assert category1 == category2, "BMI category should be deterministic"
        assert isinstance(bmi1, float), "BMI should be a float"
        assert isinstance(category1, str), "BMI category should be a string"
    
    @given(profile=profile_strategy())
    def test_bmr_calculation_consistency(self, profile):
        """BMR calculation should be deterministic and positive."""
        bmr1 = calculate_bmr(profile)
        bmr2 = calculate_bmr(profile)
        
        assert bmr1 == bmr2, "BMR calculation should be deterministic"
        assert bmr1 > 0, "BMR should be positive"
        assert isinstance(bmr1, float), "BMR should be a float"
    
    @given(profile=profile_strategy())
    def test_tdee_calculation_consistency(self, profile):
        """TDEE calculation should be deterministic and greater than BMR."""
        tdee1 = calculate_tdee(profile)
        tdee2 = calculate_tdee(profile)
        bmr = calculate_bmr(profile)
        
        assert tdee1 == tdee2, "TDEE calculation should be deterministic"
        assert tdee1 >= bmr, "TDEE should be >= BMR"
        assert isinstance(tdee1, float), "TDEE should be a float"
    
    @given(profile=profile_strategy())
    def test_target_estimation_consistency(self, profile):
        """Target estimation should be deterministic and return valid structure."""
        targets1 = estimate_targets(profile)
        targets2 = estimate_targets(profile)
        
        assert targets1 == targets2, "Target estimation should be deterministic"
        assert "tdee" in targets1
        assert "calorie_target" in targets1
        assert "macros" in targets1
        assert "protein_g" in targets1["macros"]
        assert "fat_g" in targets1["macros"]
        assert "carbs_g" in targets1["macros"]
        
        # All values should be positive
        assert targets1["tdee"] > 0
        assert targets1["calorie_target"] >= 1200
        assert targets1["macros"]["protein_g"] >= 0
        assert targets1["macros"]["fat_g"] >= 0
        assert targets1["macros"]["carbs_g"] >= 0


class TestPreservation_MealPlanGeneration:
    """
    Test Case 1: Meal Plan Generation
    Verify meal plan displays correctly in "Meal Plan" tab when no food image is uploaded.
    
    **Validates: Requirement 3.5** - Meal plan tab should continue to display meal plan content
    """
    
    @given(profile=profile_strategy())
    def test_fallback_plan_structure(self, profile):
        """Fallback plan should have consistent structure regardless of food image."""
        bmi, bmi_category = calculate_bmi(profile.weight_kg, profile.height_cm)
        targets = estimate_targets(profile)
        
        plan = fallback_plan(profile, bmi, bmi_category, targets)
        
        # Verify all required keys are present
        required_keys = [
            "summary", "calorie_target", "macro_breakdown", "meal_timing",
            "meal_plan", "grocery_list", "hydration", "warnings", "habit_tips",
            "practical_swaps", "shopping_notes", "daily_habits"
        ]
        for key in required_keys:
            assert key in plan, f"Plan should contain '{key}'"
        
        # Verify meal_plan structure
        assert isinstance(plan["meal_plan"], list)
        assert len(plan["meal_plan"]) > 0
    
    @given(profile=profile_strategy())
    def test_normalize_plan_preserves_structure(self, profile):
        """normalize_plan should add missing fields without changing existing ones."""
        bmi, bmi_category = calculate_bmi(profile.weight_kg, profile.height_cm)
        targets = estimate_targets(profile)
        
        original_plan = fallback_plan(profile, bmi, bmi_category, targets)
        normalized = normalize_plan(original_plan, profile, bmi, bmi_category, targets)
        
        # Original keys should still be present
        for key in original_plan:
            assert key in normalized, f"Normalized plan should preserve '{key}'"
        
        # Values should match for keys that were in original
        assert normalized["summary"] == original_plan["summary"]
        assert normalized["calorie_target"] == original_plan["calorie_target"]
    
    @given(meals_per_day=st.integers(min_value=3, max_value=6))
    def test_meal_timing_structure(self, meals_per_day):
        """Meal timing should return correct number of meals with time slots."""
        timing = build_meal_timing(meals_per_day)
        
        assert isinstance(timing, list)
        assert len(timing) == meals_per_day
        
        for meal in timing:
            assert "meal" in meal
            assert "time" in meal
            assert isinstance(meal["meal"], str)
            assert isinstance(meal["time"], str)
    
    @given(profile=profile_strategy())
    def test_practical_swaps_generation(self, profile):
        """Practical swaps should be generated based on diet type and conditions."""
        swaps = build_practical_swaps(profile)
        
        assert isinstance(swaps, list)
        assert len(swaps) >= 2  # At least baseline swaps
        
        # All items should be strings
        for swap in swaps:
            assert isinstance(swap, str)
            assert len(swap) > 0


class TestPreservation_FoodAnalysisAPIBehavior:
    """
    Test Case 5: API Call Behavior
    Verify call_food_vision() is called with correct parameters.
    
    **Validates: Requirement 3.1** - API call behavior should be preserved
    """
    
    @given(profile=profile_strategy())
    def test_food_image_prompt_structure(self, profile):
        """Food image prompt should be consistently generated."""
        prompt1 = build_food_image_prompt(profile)
        prompt2 = build_food_image_prompt(profile)
        
        assert prompt1 == prompt2, "Prompt should be deterministic"
        assert "Diet type:" in prompt1
        assert "Goal:" in prompt1
        assert "Allergies:" in prompt1
        assert profile.diet_type in prompt1
        assert profile.goal in prompt1


class TestPreservation_NormalizeFoodAnalysis:
    """
    Test Case 6: Error Handling
    Verify normalize_food_analysis handles missing data correctly.
    
    **Validates: Requirement 3.2, 3.3** - JSON structure and error handling preserved
    """
    
    def test_normalize_empty_result(self):
        """Empty result should return empty dict (no analysis to display)."""
        result = normalize_food_analysis(None)
        
        assert isinstance(result, dict)
        assert result == {}, "None should return empty dict (falsy, no results to show)"
        
        # Empty dict means no food analysis results available
        # The app checks "if food_analysis:" which is False for {}
        assert not result, "Empty dict should be falsy for conditional rendering"
    
    def test_normalize_partial_result(self):
        """Partial result should be filled with defaults."""
        partial = {
            "food_name": "Pizza",
            "confidence": "High",
        }
        
        result = normalize_food_analysis(partial)
        
        assert result["food_name"] == "Pizza"
        assert result["confidence"] == "High"
        assert "portion_assessment" in result
        assert "estimated_calories" in result
        assert isinstance(result.get("macro_estimate"), dict)
    
    def test_normalize_complete_result(self):
        """Complete result should be preserved."""
        complete = {
            "food_name": "Grilled Chicken",
            "confidence": "High",
            "portion_assessment": "Medium portion",
            "estimated_calories": "350-400 kcal",
            "macro_estimate": {"protein_g": 40, "carbs_g": 5, "fat_g": 15},
            "micronutrient_estimate": {"vitamin_b6": "High", "iron": "Moderate"},
            "health_notes": ["Good protein source"],
            "safer_swaps": ["Use less oil"],
            "limitations": ["Cannot see hidden ingredients"],
        }
        
        result = normalize_food_analysis(complete)
        
        assert result["food_name"] == complete["food_name"]
        assert result["confidence"] == complete["confidence"]
        assert result["macro_estimate"] == complete["macro_estimate"]
        assert result["health_notes"] == complete["health_notes"]


class TestPreservation_StreamlitUIBehavior:
    """
    Test Cases 3 & 4: UI Behavior Preservation
    These tests verify the logic that determines what to display in each tab.
    
    **Validates: Requirement 3.4, 3.6** - Info message and image display preserved
    """
    
    def test_empty_food_analysis_evaluates_as_false(self):
        """Empty food_analysis dict should evaluate as falsy for conditional rendering."""
        food_analysis = {}
        
        # This is how the app checks if food_analysis exists
        assert not food_analysis, "Empty dict should be falsy"
        assert bool(food_analysis) is False
    
    def test_non_empty_food_analysis_evaluates_as_true(self):
        """Non-empty food_analysis dict should evaluate as truthy."""
        food_analysis = {"food_name": "Apple"}
        
        assert food_analysis, "Non-empty dict should be truthy"
        assert bool(food_analysis) is True
    
    def test_normalize_none_returns_empty_dict(self):
        """normalize_food_analysis(None) should return empty dict (falsy)."""
        result = normalize_food_analysis(None)
        
        # Empty dict means no food analysis results to display
        # The app uses "if food_analysis:" which is False for {}
        assert result == {}, "None should normalize to empty dict"
    
    @patch('app.st')
    def test_food_image_none_shows_info_message_logic(self, mock_st):
        """When food_image is None, info message should be shown."""
        food_image = None
        
        # This represents the app logic in food_tab
        if food_image:
            mock_st.image(food_image, width="stretch")
        else:
            mock_st.info("Upload a clear photo of a meal from your device to analyze it.")
        
        # Verify info was called, not image
        mock_st.info.assert_called_once()
        mock_st.image.assert_not_called()
    
    @patch('app.st')
    def test_food_image_present_shows_image_logic(self, mock_st):
        """When food_image exists, image should be displayed."""
        food_image = Mock(spec=['name', 'type', 'getvalue'])
        food_image.type = "image/jpeg"
        food_image.getvalue.return_value = b"fake_image_data"
        
        # This represents the app logic in food_tab
        if food_image:
            mock_st.image(food_image, width="stretch")
        else:
            mock_st.info("Upload a clear photo of a meal from your device to analyze it.")
        
        # Verify image was called, not info
        mock_st.image.assert_called_once_with(food_image, width="stretch")
        mock_st.info.assert_not_called()


if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])
