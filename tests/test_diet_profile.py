"""
Unit tests for DietProfile model.

Tests the DietProfile dataclass serialization and deserialization functionality.
"""

import pytest
from models.diet_profile import DietProfile


class TestDietProfile:
    """Tests for DietProfile dataclass."""
    
    def test_diet_profile_creation(self):
        """Test creating a DietProfile instance."""
        profile = DietProfile(
            age=28,
            gender="Male",
            weight_kg=70.0,
            height_cm=170.0,
            activity_level="Moderately active",
            goal="Muscle gain",
            meals_per_day=4,
            cuisine="Indian",
            diet_type="High-protein",
            allergies="peanuts",
            medical_conditions="",
            notes="Training 5 days a week"
        )
        
        assert profile.age == 28
        assert profile.gender == "Male"
        assert profile.weight_kg == 70.0
        assert profile.height_cm == 170.0
        assert profile.activity_level == "Moderately active"
        assert profile.goal == "Muscle gain"
        assert profile.meals_per_day == 4
        assert profile.cuisine == "Indian"
        assert profile.diet_type == "High-protein"
        assert profile.allergies == "peanuts"
        assert profile.medical_conditions == ""
        assert profile.notes == "Training 5 days a week"
    
    def test_diet_profile_immutable(self):
        """Test that DietProfile is immutable (frozen=True)."""
        profile = DietProfile(
            age=28,
            gender="Male",
            weight_kg=70.0,
            height_cm=170.0,
            activity_level="Moderately active",
            goal="Muscle gain",
            meals_per_day=4,
            cuisine="Indian",
            diet_type="High-protein",
            allergies="peanuts",
            medical_conditions="",
            notes="Training 5 days a week"
        )
        
        # Attempting to modify should raise an error
        with pytest.raises(AttributeError):
            profile.age = 30
    
    def test_to_dict(self):
        """Test to_dict() method converts profile to dictionary."""
        profile = DietProfile(
            age=28,
            gender="Male",
            weight_kg=70.0,
            height_cm=170.0,
            activity_level="Moderately active",
            goal="Muscle gain",
            meals_per_day=4,
            cuisine="Indian",
            diet_type="High-protein",
            allergies="peanuts",
            medical_conditions="",
            notes="Training 5 days a week"
        )
        
        result = profile.to_dict()
        
        assert isinstance(result, dict)
        assert result["age"] == 28
        assert result["gender"] == "Male"
        assert result["weight_kg"] == 70.0
        assert result["height_cm"] == 170.0
        assert result["activity_level"] == "Moderately active"
        assert result["goal"] == "Muscle gain"
        assert result["meals_per_day"] == 4
        assert result["cuisine"] == "Indian"
        assert result["diet_type"] == "High-protein"
        assert result["allergies"] == "peanuts"
        assert result["medical_conditions"] == ""
        assert result["notes"] == "Training 5 days a week"
    
    def test_from_dict(self):
        """Test from_dict() class method creates profile from dictionary."""
        data = {
            "age": 28,
            "gender": "Male",
            "weight_kg": 70.0,
            "height_cm": 170.0,
            "activity_level": "Moderately active",
            "goal": "Muscle gain",
            "meals_per_day": 4,
            "cuisine": "Indian",
            "diet_type": "High-protein",
            "allergies": "peanuts",
            "medical_conditions": "",
            "notes": "Training 5 days a week"
        }
        
        profile = DietProfile.from_dict(data)
        
        assert isinstance(profile, DietProfile)
        assert profile.age == 28
        assert profile.gender == "Male"
        assert profile.weight_kg == 70.0
        assert profile.height_cm == 170.0
        assert profile.activity_level == "Moderately active"
        assert profile.goal == "Muscle gain"
        assert profile.meals_per_day == 4
        assert profile.cuisine == "Indian"
        assert profile.diet_type == "High-protein"
        assert profile.allergies == "peanuts"
        assert profile.medical_conditions == ""
        assert profile.notes == "Training 5 days a week"
    
    def test_serialization_roundtrip(self):
        """Test that to_dict() and from_dict() are inverses (round-trip property)."""
        original = DietProfile(
            age=35,
            gender="Female",
            weight_kg=65.0,
            height_cm=165.0,
            activity_level="Lightly active",
            goal="Weight loss",
            meals_per_day=5,
            cuisine="Mediterranean",
            diet_type="Low-carb",
            allergies="shellfish, dairy",
            medical_conditions="diabetes",
            notes="Prefers vegetarian options"
        )
        
        # Serialize and deserialize
        data = original.to_dict()
        restored = DietProfile.from_dict(data)
        
        # Should be equal
        assert restored == original
    
    def test_empty_string_fields(self):
        """Test that empty string fields work correctly."""
        profile = DietProfile(
            age=25,
            gender="Male",
            weight_kg=75.0,
            height_cm=180.0,
            activity_level="Sedentary",
            goal="Maintain weight",
            meals_per_day=3,
            cuisine="American",
            diet_type="Standard",
            allergies="",
            medical_conditions="",
            notes=""
        )
        
        assert profile.allergies == ""
        assert profile.medical_conditions == ""
        assert profile.notes == ""
        
        # Verify serialization handles empty strings
        data = profile.to_dict()
        assert data["allergies"] == ""
        assert data["medical_conditions"] == ""
        assert data["notes"] == ""


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
