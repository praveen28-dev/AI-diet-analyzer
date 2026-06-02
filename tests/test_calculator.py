"""
Unit tests for calculator service.

Tests BMI, BMR, TDEE, calorie target, and macro calculations.
"""

import pytest
from hypothesis import given, settings
from hypothesis import strategies as st
from models.diet_profile import DietProfile
from services.calculator import (
    CalculationError,
    calculate_bmi,
    calculate_bmr,
    calculate_tdee,
    calculate_calorie_target,
    calculate_macros
)


class TestCalculateBMI:
    """Tests for BMI calculation."""
    
    def test_bmi_normal_case(self):
        """Test BMI calculation with typical values."""
        bmi, category = calculate_bmi(70.0, 170.0)
        expected_bmi = 70.0 / (1.7 ** 2)
        assert abs(bmi - expected_bmi) < 0.01
        assert category == "Normal"
    
    def test_bmi_underweight(self):
        """Test BMI categorization for underweight."""
        bmi, category = calculate_bmi(45.0, 170.0)
        assert category == "Underweight"
        assert bmi < 18.5
    
    def test_bmi_overweight(self):
        """Test BMI categorization for overweight."""
        bmi, category = calculate_bmi(85.0, 170.0)
        assert category == "Overweight"
        assert 25 <= bmi < 30
    
    def test_bmi_obese(self):
        """Test BMI categorization for obese."""
        bmi, category = calculate_bmi(95.0, 170.0)
        assert category == "Obese"
        assert bmi >= 30
    
    def test_bmi_zero_height_raises_error(self):
        """Test that zero height raises CalculationError."""
        with pytest.raises(CalculationError) as exc_info:
            calculate_bmi(70.0, 0)
        assert "Height must be greater than 0" in str(exc_info.value)
    
    def test_bmi_negative_height_raises_error(self):
        """Test that negative height raises CalculationError."""
        with pytest.raises(CalculationError) as exc_info:
            calculate_bmi(70.0, -170.0)
        assert "Height must be greater than 0" in str(exc_info.value)
    
    # Task 4.5: Unit tests for BMI category boundaries and edge cases
    def test_bmi_boundary_underweight_to_normal(self):
        """Test BMI boundary at 18.5 (underweight to normal).
        
        **Validates: Requirements 11.4**
        """
        # Just below 18.5 should be underweight
        height_cm = 170.0
        weight_kg = 18.4 * (1.7 ** 2)  # BMI = 18.4
        bmi, category = calculate_bmi(weight_kg, height_cm)
        assert bmi < 18.5
        assert category == "Underweight"
        
        # At 18.5 should be normal
        weight_kg = 18.5 * (1.7 ** 2)  # BMI = 18.5
        bmi, category = calculate_bmi(weight_kg, height_cm)
        assert bmi >= 18.5
        assert category == "Normal"
    
    def test_bmi_boundary_normal_to_overweight(self):
        """Test BMI boundary at 25 (normal to overweight).
        
        **Validates: Requirements 11.4**
        """
        # Just below 25 should be normal
        height_cm = 170.0
        weight_kg = 24.9 * (1.7 ** 2)
        bmi, category = calculate_bmi(weight_kg, height_cm)
        assert bmi < 25
        assert category == "Normal"
        
        # Just above 25 should be overweight
        weight_kg = 25.1 * (1.7 ** 2)
        bmi, category = calculate_bmi(weight_kg, height_cm)
        assert bmi > 25
        assert category == "Overweight"
    
    def test_bmi_boundary_overweight_to_obese(self):
        """Test BMI boundary at 30 (overweight to obese).
        
        **Validates: Requirements 11.4**
        """
        # Just below 30 should be overweight
        height_cm = 170.0
        weight_kg = 29.9 * (1.7 ** 2)  # BMI = 29.9
        bmi, category = calculate_bmi(weight_kg, height_cm)
        assert bmi < 30
        assert category == "Overweight"
        
        # At 30 should be obese
        weight_kg = 30.0 * (1.7 ** 2)  # BMI = 30.0
        bmi, category = calculate_bmi(weight_kg, height_cm)
        assert bmi >= 30
        assert category == "Obese"
    
    def test_bmi_negative_weight(self):
        """Test BMI calculation with negative weight.
        
        **Validates: Requirements 11.5**
        
        Note: While negative weight is mathematically calculable,
        it's invalid input that should be caught by validators.
        Calculator computes the formula result.
        """
        # Negative weight should still calculate mathematically
        # but will produce negative BMI
        bmi, category = calculate_bmi(-70.0, 170.0)
        assert bmi < 0
        # Category will still be assigned based on value
        assert category == "Underweight"  # negative BMI < 18.5
    
    def test_bmi_zero_weight(self):
        """Test BMI calculation with zero weight.
        
        **Validates: Requirements 11.5**
        """
        # Zero weight should produce BMI of 0
        bmi, category = calculate_bmi(0.0, 170.0)
        assert abs(bmi - 0.0) < 0.01
        assert category == "Underweight"  # 0 < 18.5
    
    def test_bmi_exact_boundary_values(self):
        """Test BMI at exact category boundary values.
        
        **Validates: Requirements 11.4**
        """
        height_cm = 170.0
        
        # Test exact boundary: BMI = 18.5
        weight_18_5 = 18.5 * (1.7 ** 2)
        bmi, category = calculate_bmi(weight_18_5, height_cm)
        assert abs(bmi - 18.5) < 0.01
        assert category == "Normal"
        
        # Test slightly above boundary: BMI = 25.1
        weight_25 = 25.1 * (1.7 ** 2)
        bmi, category = calculate_bmi(weight_25, height_cm)
        assert bmi > 25
        assert category == "Overweight"
        
        # Test slightly above boundary: BMI = 30.1
        weight_30 = 30.1 * (1.7 ** 2)
        bmi, category = calculate_bmi(weight_30, height_cm)
        assert bmi > 30
        assert category == "Obese"


class TestCalculateBMR:
    """Tests for BMR calculation."""
    
    def test_bmr_male(self):
        """Test BMR calculation for male profile."""
        profile = DietProfile(
            age=30,
            gender="Male",
            weight_kg=70.0,
            height_cm=170.0,
            activity_level="Moderately active",
            goal="Maintain weight",
            meals_per_day=3,
            cuisine="Indian",
            diet_type="Balanced",
            allergies="",
            medical_conditions="",
            notes=""
        )
        bmr = calculate_bmr(profile)
        expected = 10 * 70.0 + 6.25 * 170.0 - 5 * 30 + 5
        assert abs(bmr - expected) < 0.01
    
    def test_bmr_female(self):
        """Test BMR calculation for female profile."""
        profile = DietProfile(
            age=25,
            gender="Female",
            weight_kg=60.0,
            height_cm=165.0,
            activity_level="Lightly active",
            goal="Weight loss",
            meals_per_day=4,
            cuisine="Mediterranean",
            diet_type="Low-carb",
            allergies="",
            medical_conditions="",
            notes=""
        )
        bmr = calculate_bmr(profile)
        expected = 10 * 60.0 + 6.25 * 165.0 - 5 * 25 - 161
        assert abs(bmr - expected) < 0.01


class TestCalculateTDEE:
    """Tests for TDEE calculation."""
    
    def test_tdee_sedentary(self):
        """Test TDEE calculation for sedentary activity level."""
        profile = DietProfile(
            age=30,
            gender="Male",
            weight_kg=70.0,
            height_cm=170.0,
            activity_level="Sedentary",
            goal="Maintain weight",
            meals_per_day=3,
            cuisine="Indian",
            diet_type="Balanced",
            allergies="",
            medical_conditions="",
            notes=""
        )
        tdee = calculate_tdee(profile)
        bmr = calculate_bmr(profile)
        expected = bmr * 1.2
        assert abs(tdee - expected) < 0.01
    
    def test_tdee_very_active(self):
        """Test TDEE calculation for very active level."""
        profile = DietProfile(
            age=25,
            gender="Female",
            weight_kg=60.0,
            height_cm=165.0,
            activity_level="Very active",
            goal="Muscle gain",
            meals_per_day=5,
            cuisine="Asian",
            diet_type="High-protein",
            allergies="",
            medical_conditions="",
            notes=""
        )
        tdee = calculate_tdee(profile)
        bmr = calculate_bmr(profile)
        expected = bmr * 1.725
        assert abs(tdee - expected) < 0.01


class TestCalculateCalorieTarget:
    """Tests for calorie target calculation."""
    
    def test_calorie_target_weight_loss(self):
        """Test calorie target for weight loss goal."""
        profile = DietProfile(
            age=30,
            gender="Male",
            weight_kg=85.0,
            height_cm=175.0,
            activity_level="Moderately active",
            goal="Weight loss",
            meals_per_day=4,
            cuisine="Indian",
            diet_type="Low-carb",
            allergies="",
            medical_conditions="",
            notes=""
        )
        target = calculate_calorie_target(profile)
        tdee = calculate_tdee(profile)
        expected = max(1200, tdee - 450)
        assert abs(target - expected) < 0.01
    
    def test_calorie_target_muscle_gain(self):
        """Test calorie target for muscle gain goal."""
        profile = DietProfile(
            age=25,
            gender="Male",
            weight_kg=70.0,
            height_cm=170.0,
            activity_level="Very active",
            goal="Muscle gain",
            meals_per_day=5,
            cuisine="Western",
            diet_type="High-protein",
            allergies="",
            medical_conditions="",
            notes=""
        )
        target = calculate_calorie_target(profile)
        tdee = calculate_tdee(profile)
        expected = max(1200, tdee + 300)
        assert abs(target - expected) < 0.01
    
    def test_calorie_target_minimum_1200(self):
        """Test that calorie target never goes below 1200."""
        # Create a profile that would result in very low calories
        profile = DietProfile(
            age=80,
            gender="Female",
            weight_kg=40.0,
            height_cm=150.0,
            activity_level="Sedentary",
            goal="Weight loss",
            meals_per_day=3,
            cuisine="Asian",
            diet_type="Low-carb",
            allergies="",
            medical_conditions="",
            notes=""
        )
        target = calculate_calorie_target(profile)
        assert target >= 1200


class TestCalculateMacros:
    """Tests for macro calculation."""
    
    def test_macros_muscle_gain(self):
        """Test macro calculation for muscle gain goal."""
        profile = DietProfile(
            age=25,
            gender="Male",
            weight_kg=70.0,
            height_cm=175.0,
            activity_level="Very active",
            goal="Muscle gain",
            meals_per_day=5,
            cuisine="Western",
            diet_type="High-protein",
            allergies="",
            medical_conditions="",
            notes=""
        )
        calorie_target = 2800.0
        macros = calculate_macros(profile, calorie_target)
        
        # Protein should be 2.0 * weight for muscle gain
        assert abs(macros["protein_g"] - 140.0) < 0.01
        
        # Fat should be 28% of calories / 9
        expected_fat = (calorie_target * 0.28) / 9
        assert abs(macros["fat_g"] - expected_fat) < 0.01
        
        # Check that we have carbs key
        assert "carbs_g" in macros
        assert macros["carbs_g"] > 0
    
    def test_macros_weight_loss(self):
        """Test macro calculation for weight loss goal."""
        profile = DietProfile(
            age=30,
            gender="Female",
            weight_kg=65.0,
            height_cm=165.0,
            activity_level="Lightly active",
            goal="Weight loss",
            meals_per_day=4,
            cuisine="Mediterranean",
            diet_type="Balanced",
            allergies="",
            medical_conditions="",
            notes=""
        )
        calorie_target = 1800.0
        macros = calculate_macros(profile, calorie_target)
        
        # Protein should be 1.6 * weight for non-muscle gain
        assert abs(macros["protein_g"] - 104.0) < 0.01
        
        # Fat should be 28% of calories / 9
        expected_fat = (calorie_target * 0.28) / 9
        assert abs(macros["fat_g"] - expected_fat) < 0.01
        
        # Verify all macros are present
        assert all(key in macros for key in ["protein_g", "fat_g", "carbs_g"])
        assert all(macros[key] > 0 for key in ["protein_g", "fat_g", "carbs_g"])



class TestBMIProperty:
    """Property-based tests for BMI calculation."""
    
    @given(
        weight_kg=st.floats(min_value=20.0, max_value=300.0, allow_nan=False, allow_infinity=False),
        height_cm=st.floats(min_value=100.0, max_value=250.0, allow_nan=False, allow_infinity=False)
    )
    @settings(max_examples=100)
    def test_bmi_formula_correctness(self, weight_kg: float, height_cm: float):
        """Property 1: BMI Calculation Formula Correctness
        
        **Validates: Requirements 11.1**
        
        For any valid weight (20.0-300.0 kg) and height (100.0-250.0 cm),
        the BMI calculation SHALL produce a result equal to
        `weight_kg / (height_cm / 100)^2` rounded to 1 decimal place.
        """
        bmi, _ = calculate_bmi(weight_kg, height_cm)
        
        # Calculate expected BMI using the formula
        height_m = height_cm / 100.0
        expected_bmi = weight_kg / (height_m ** 2)
        
        # Assert BMI equals formula result rounded to 1 decimal place
        assert abs(bmi - expected_bmi) < 0.1, \
            f"BMI {bmi} does not match expected {expected_bmi} for weight={weight_kg}, height={height_cm}"


class TestTDEEProperty:
    """Property-based tests for TDEE calculation."""
    
    @given(
        age=st.integers(min_value=10, max_value=100),
        gender=st.sampled_from(["Male", "Female"]),
        weight_kg=st.floats(min_value=20.0, max_value=300.0, allow_nan=False, allow_infinity=False),
        height_cm=st.floats(min_value=100.0, max_value=250.0, allow_nan=False, allow_infinity=False),
        activity_level=st.sampled_from(["Sedentary", "Lightly active", "Moderately active", "Very active", "Extra active"]),
        goal=st.sampled_from(["Weight loss", "Maintain weight", "Muscle gain"]),
        meals_per_day=st.integers(min_value=3, max_value=6),
        cuisine=st.sampled_from(["Indian", "Western", "Asian", "Mediterranean"]),
        diet_type=st.sampled_from(["Balanced", "High-protein", "Low-carb", "Vegan", "Vegetarian"])
    )
    @settings(max_examples=100)
    def test_tdee_formula_correctness(self, age, gender, weight_kg, height_cm, activity_level, 
                                     goal, meals_per_day, cuisine, diet_type):
        """Property 4: TDEE Calculation Formula Correctness
        
        **Validates: Requirements 11.3**
        
        For any valid DietProfile with valid activity_level, the TDEE calculation
        SHALL produce a result equal to `BMR * activity_multiplier` where
        activity_multiplier is from ACTIVITY_MULTIPLIERS configuration,
        rounded to 0 decimal places.
        """
        from config import ACTIVITY_MULTIPLIERS
        
        profile = DietProfile(
            age=age,
            gender=gender,
            weight_kg=weight_kg,
            height_cm=height_cm,
            activity_level=activity_level,
            goal=goal,
            meals_per_day=meals_per_day,
            cuisine=cuisine,
            diet_type=diet_type,
            allergies="",
            medical_conditions="",
            notes=""
        )
        
        tdee = calculate_tdee(profile)
        bmr = calculate_bmr(profile)
        activity_multiplier = ACTIVITY_MULTIPLIERS[activity_level]
        expected_tdee = bmr * activity_multiplier
        
        # Assert TDEE equals BMR * activity_multiplier
        assert abs(tdee - expected_tdee) < 1.0, \
            f"TDEE {tdee} does not match expected {expected_tdee} (BMR={bmr} * multiplier={activity_multiplier})"
    
    @given(
        weight_kg=st.floats(min_value=20.0, max_value=300.0, allow_nan=False, allow_infinity=False),
        height_cm=st.floats(min_value=100.0, max_value=250.0, allow_nan=False, allow_infinity=False)
    )
    @settings(max_examples=100)
    def test_bmi_idempotence(self, weight_kg: float, height_cm: float):
        """Property: BMI Calculation Idempotence
        
        **Validates: Requirements 11.6**
        
        For all valid inputs, calculating BMI with the same weight and height
        SHALL produce consistent results (idempotence property).
        """
        # Call calculate_bmi twice with the same inputs
        bmi1, category1 = calculate_bmi(weight_kg, height_cm)
        bmi2, category2 = calculate_bmi(weight_kg, height_cm)
        
        # Assert both calls produce identical results
        assert bmi1 == bmi2, \
            f"BMI calculation not idempotent: first call={bmi1}, second call={bmi2}"
        assert category1 == category2, \
            f"BMI category not idempotent: first call={category1}, second call={category2}"


class TestBMRProperty:
    """Property-based tests for BMR calculation."""
    
    @given(
        age=st.integers(min_value=10, max_value=100),
        weight_kg=st.floats(min_value=20.0, max_value=300.0, allow_nan=False, allow_infinity=False),
        height_cm=st.floats(min_value=100.0, max_value=250.0, allow_nan=False, allow_infinity=False)
    )
    @settings(max_examples=100)
    def test_bmr_formula_correctness_male(self, age: int, weight_kg: float, height_cm: float):
        """Property 2: BMR Calculation Formula Correctness (Male)
        
        **Validates: Requirements 11.2**
        
        For any valid DietProfile with gender="Male", age (10-100),
        weight (20.0-300.0 kg), and height (100.0-250.0 cm),
        the BMR calculation SHALL produce a result equal to
        `10 * weight_kg + 6.25 * height_cm - 5 * age + 5` rounded to 0 decimal places.
        """
        # Create a male profile with valid inputs
        profile = DietProfile(
            age=age,
            gender="Male",
            weight_kg=weight_kg,
            height_cm=height_cm,
            activity_level="Moderately active",
            goal="Maintain weight",
            meals_per_day=3,
            cuisine="Indian",
            diet_type="Balanced",
            allergies="",
            medical_conditions="",
            notes=""
        )
        
        # Calculate BMR
        bmr = calculate_bmr(profile)
        
        # Calculate expected BMR using Mifflin-St Jeor equation for males
        expected_bmr = 10 * weight_kg + 6.25 * height_cm - 5 * age + 5
        
        # Assert BMR equals formula result (allowing small floating point error)
        assert abs(bmr - expected_bmr) < 0.01, \
            f"BMR {bmr} does not match expected {expected_bmr} for age={age}, weight={weight_kg}, height={height_cm}"
    
    @given(
        age=st.integers(min_value=10, max_value=100),
        weight_kg=st.floats(min_value=20.0, max_value=300.0, allow_nan=False, allow_infinity=False),
        height_cm=st.floats(min_value=100.0, max_value=250.0, allow_nan=False, allow_infinity=False)
    )
    @settings(max_examples=100)
    def test_bmr_formula_correctness_female(self, age: int, weight_kg: float, height_cm: float):
        """Property 3: BMR Calculation Formula Correctness (Female)
        
        **Validates: Requirements 11.2**
        
        For any valid DietProfile with gender="Female", age (10-100),
        weight (20.0-300.0 kg), and height (100.0-250.0 cm),
        the BMR calculation SHALL produce a result equal to
        `10 * weight_kg + 6.25 * height_cm - 5 * age - 161` rounded to 0 decimal places.
        """
        # Create a female profile with valid inputs
        profile = DietProfile(
            age=age,
            gender="Female",
            weight_kg=weight_kg,
            height_cm=height_cm,
            activity_level="Lightly active",
            goal="Weight loss",
            meals_per_day=4,
            cuisine="Mediterranean",
            diet_type="Balanced",
            allergies="",
            medical_conditions="",
            notes=""
        )
        
        # Calculate BMR
        bmr = calculate_bmr(profile)
        
        # Calculate expected BMR using Mifflin-St Jeor equation for females
        expected_bmr = 10 * weight_kg + 6.25 * height_cm - 5 * age - 161
        
        # Assert BMR equals formula result (allowing small floating point error)
        assert abs(bmr - expected_bmr) < 0.01, \
            f"BMR {bmr} does not match expected {expected_bmr} for age={age}, weight={weight_kg}, height={height_cm}"
