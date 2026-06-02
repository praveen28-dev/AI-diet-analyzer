"""
Diet Profile data model.

This module defines the DietProfile dataclass representing user dietary profile
containing all inputs required for meal plan generation.
"""

from dataclasses import dataclass, asdict


@dataclass(frozen=True)
class DietProfile:
    """User dietary profile containing all inputs for meal plan generation.
    
    This is an immutable data structure that captures all user information
    needed to generate a personalized meal plan.
    
    Attributes:
        age: User age in years
        gender: User gender ("Male" or "Female")
        weight_kg: User weight in kilograms
        height_cm: User height in centimeters
        activity_level: User activity level (e.g., "Sedentary", "Moderately active")
        goal: User goal (e.g., "Weight loss", "Muscle gain", "Maintain weight")
        meals_per_day: Number of meals per day (3-6)
        cuisine: Preferred cuisine (e.g., "Indian", "Mediterranean")
        diet_type: Diet type (e.g., "High-protein", "Vegan", "Low-carb")
        allergies: Comma-separated list of allergies or empty string
        medical_conditions: Comma-separated list of medical conditions or empty string
        notes: Additional notes or preferences
    """
    age: int
    gender: str
    weight_kg: float
    height_cm: float
    activity_level: str
    goal: str
    meals_per_day: int
    cuisine: str
    diet_type: str
    allergies: str
    medical_conditions: str
    notes: str
    
    def to_dict(self) -> dict:
        """Convert to dictionary for serialization.
        
        Returns:
            Dictionary representation of the profile
        """
        return asdict(self)
    
    @classmethod
    def from_dict(cls, data: dict) -> "DietProfile":
        """Create from dictionary for deserialization.
        
        Args:
            data: Dictionary containing profile data
            
        Returns:
            DietProfile instance
        """
        return cls(**data)
