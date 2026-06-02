import json
import os
import re
from dataclasses import dataclass
from typing import Any

import requests
import streamlit as st
from dotenv import load_dotenv

GROQ_API_URL = "https://api.groq.com/openai/v1/chat/completions"
DEFAULT_MODEL = "llama-3.3-70b-versatile"
VISION_MODEL = "llama-3.2-90b-vision-preview"
MUSCLE_GAIN_GOAL = "Muscle gain"
DEFAULT_DINNER_TIME = "07:30 PM"
DEFAULT_SNACK_TIME = "04:00 PM"
PANEL_OPEN = "<div class='panel'>"
PANEL_CLOSE = "</div>"

load_dotenv()


@dataclass
class DietProfile:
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


ACTIVITY_MULTIPLIERS = {
    "Sedentary": 1.2,
    "Lightly active": 1.375,
    "Moderately active": 1.55,
    "Very active": 1.725,
    "Extra active": 1.9,
}

GOAL_CALORIE_ADJUSTMENTS = {
    "Weight loss": -450,
    "Maintain weight": 0,
    MUSCLE_GAIN_GOAL: 300,
}


st.set_page_config(page_title="AI Diet Analyzer", page_icon="🥗", layout="wide")

st.markdown(
    """
    <style>
        .stApp {
            background:
                radial-gradient(circle at top left, rgba(15, 118, 110, 0.14), transparent 32%),
                radial-gradient(circle at top right, rgba(59, 130, 246, 0.12), transparent 28%),
                linear-gradient(180deg, #08111f 0%, #0b1220 100%);
        }
        .block-container {
            padding-top: 1.1rem;
            padding-bottom: 2rem;
        }
        .hero {
            padding: 1.2rem 1.4rem;
            border-radius: 18px;
            background: linear-gradient(135deg, #0f172a 0%, #1e293b 48%, #0f766e 100%);
            color: #f8fafc;
            box-shadow: 0 12px 32px rgba(15, 23, 42, 0.25);
            margin-bottom: 1rem;
        }
        .hero h1 { margin: 0; font-size: 2.1rem; }
        .hero p { margin: 0.35rem 0 0; color: #dbeafe; }
        .panel {
            padding: 1rem 1.05rem;
            border-radius: 18px;
            background: rgba(15, 23, 42, 0.62);
            border: 1px solid rgba(148, 163, 184, 0.16);
            box-shadow: 0 10px 24px rgba(2, 6, 23, 0.22);
        }
        .panel h3, .panel h4 {
            margin-top: 0;
        }
        .metric-card {
            padding: 1rem;
            border-radius: 16px;
            background: #ffffff;
            border: 1px solid rgba(15, 23, 42, 0.08);
            box-shadow: 0 6px 20px rgba(15, 23, 42, 0.06);
        }
        .small-label {
            text-transform: uppercase;
            letter-spacing: 0.08em;
            font-size: 0.72rem;
            color: #64748b;
            margin-bottom: 0.25rem;
        }
        .big-value {
            font-size: 1.8rem;
            font-weight: 700;
            color: #0f172a;
            margin: 0;
        }
        .stTabs [data-baseweb="tab-list"] {
            gap: 0.5rem;
        }
        .stTabs [data-baseweb="tab"] {
            border-radius: 999px;
            padding: 0.4rem 0.8rem;
            background: rgba(15, 23, 42, 0.6);
        }
    </style>
    """,
    unsafe_allow_html=True,
)

st.markdown(
    "<div class='hero'><h1>🥗 AI Diet Analyzer</h1><p>Personalized calorie, macro, and meal-plan guidance powered by AI.</p></div>",
    unsafe_allow_html=True,
)


def get_api_key() -> str:
    return os.getenv("GROQ_API_KEY", "")


def parse_float(value: Any, default: float = 0.0) -> float:
    try:
        return float(value)
    except (TypeError, ValueError):
        return default


def calculate_bmi(weight_kg: float, height_cm: float) -> tuple[float, str]:
    if height_cm <= 0:
        return 0.0, "Unknown"
    bmi = weight_kg / ((height_cm / 100) ** 2)
    if bmi < 18.5:
        category = "Underweight"
    elif bmi < 25:
        category = "Normal"
    elif bmi < 30:
        category = "Overweight"
    else:
        category = "Obese"
    return round(bmi, 1), category


def calculate_bmr(profile: DietProfile) -> float:
    if profile.gender == "Male":
        base = 10 * profile.weight_kg + 6.25 * profile.height_cm - 5 * profile.age + 5
    else:
        base = 10 * profile.weight_kg + 6.25 * profile.height_cm - 5 * profile.age - 161
    return round(base, 0)


def calculate_tdee(profile: DietProfile) -> float:
    bmr = calculate_bmr(profile)
    multiplier = ACTIVITY_MULTIPLIERS.get(profile.activity_level, 1.2)
    return round(bmr * multiplier, 0)


def estimate_targets(profile: DietProfile) -> dict[str, float | dict[str, float]]:
    tdee = calculate_tdee(profile)
    calorie_target = max(1200, tdee + GOAL_CALORIE_ADJUSTMENTS.get(profile.goal, 0))
    if profile.goal == MUSCLE_GAIN_GOAL:
        protein_g = round(profile.weight_kg * 2.0, 0)
    else:
        protein_g = round(profile.weight_kg * 1.6, 0)
    fat_g = round((calorie_target * 0.28) / 9, 0)
    carb_g = round((calorie_target - (protein_g * 4) - (fat_g * 9)) / 4, 0)
    return {
        "tdee": tdee,
        "calorie_target": round(calorie_target, 0),
        "macros": {
            "protein_g": max(0, protein_g),
            "fat_g": max(0, fat_g),
            "carbs_g": max(0, carb_g),
        },
    }


def build_meal_timing(meals_per_day: int) -> list[dict[str, str]]:
    templates = {
        3: [("Breakfast", "08:00 AM"), ("Lunch", "01:00 PM"), ("Dinner", DEFAULT_DINNER_TIME)],
        4: [("Breakfast", "08:00 AM"), ("Lunch", "12:30 PM"), ("Snack", DEFAULT_SNACK_TIME), ("Dinner", DEFAULT_DINNER_TIME)],
        5: [
            ("Breakfast", "07:30 AM"),
            ("Mid-morning snack", "10:30 AM"),
            ("Lunch", "01:00 PM"),
            ("Snack", DEFAULT_SNACK_TIME),
            ("Dinner", DEFAULT_DINNER_TIME),
        ],
        6: [
            ("Breakfast", "07:00 AM"),
            ("Snack", "09:30 AM"),
            ("Lunch", "12:30 PM"),
            ("Snack", "03:30 PM"),
            ("Dinner", "07:00 PM"),
            ("Light snack", "09:00 PM"),
        ],
    }
    selected = templates.get(meals_per_day, templates[4])
    return [{"meal": meal, "time": time} for meal, time in selected]


def build_practical_swaps(profile: DietProfile) -> list[str]:
    swaps = [
        "If you miss a meal, use a protein-forward backup like yogurt, eggs, tofu, or a protein shake.",
        "Keep fruit, nuts, roasted chana, or hummus around so you do not default to packaged snacks.",
    ]

    diet_type = profile.diet_type.lower()
    allergies = profile.allergies.lower()
    conditions = profile.medical_conditions.lower()

    if "vegan" in diet_type:
        swaps.append("Replace dairy with soy milk, tofu, tempeh, or unsweetened plant yogurt.")
    elif "vegetarian" in diet_type:
        swaps.append("Replace meat-based protein with paneer, tofu, lentils, chickpeas, or soy chunks.")

    if "low-carb" in diet_type:
        swaps.append("Use cauliflower rice, extra vegetables, and salad instead of larger rice or roti portions.")

    if "diabetes" in conditions:
        swaps.append("Prioritize high-fiber carbs, avoid sugary drinks, and pair carbs with protein or fat.")

    if "hypertension" in conditions or "blood pressure" in conditions:
        swaps.append("Choose low-sodium foods, limit pickles and packaged snacks, and season with herbs and lemon.")

    if allergies:
        swaps.append(f"Double-check labels for {profile.allergies} and keep a safe substitute meal ready.")

    return swaps


def build_affordable_shopping_notes(profile: DietProfile, targets: dict[str, Any]) -> list[str]:
    notes = [
        "Buy proteins in bulk where possible and rotate between eggs, lentils, dairy, tofu, and chicken/fish.",
        "Choose seasonal vegetables and fruit to reduce the weekly bill.",
        f"For a {int(targets['calorie_target'])}-calorie plan, prep 2 to 3 core proteins and 2 carb bases for the week.",
    ]

    if profile.goal == "Weight loss":
        notes.append("Use smaller snack portions and keep calorie-dense extras like nuts and cheese measured.")
    elif profile.goal == MUSCLE_GAIN_GOAL:
        notes.append("Batch-cook protein portions and keep easy calorie boosters like rice, oats, milk, and peanut butter ready.")

    return notes


def build_daily_habits(profile: DietProfile) -> list[str]:
    habits = [
        "Drink a glass of water before each meal to improve consistency and appetite control.",
        "Walk for 10 minutes after one or two meals to support digestion and daily activity.",
        "Pack tomorrow's breakfast or lunch the night before if your mornings are busy.",
    ]

    if profile.notes:
        habits.append(f"Apply your note: {profile.notes}")

    return habits


def build_prompt(profile: DietProfile, bmi: float, bmi_category: str, targets: dict[str, Any]) -> str:
    return f"""
You are a certified nutrition assistant. Create a practical, healthy diet plan.
Return STRICT JSON only with keys:
summary, calorie_target, macro_breakdown, meal_plan, grocery_list, hydration, warnings, habit_tips, meal_timing, practical_swaps, shopping_notes, daily_habits.

User profile:
- Age: {profile.age}
- Gender: {profile.gender}
- Weight: {profile.weight_kg} kg
- Height: {profile.height_cm} cm
- BMI: {bmi} ({bmi_category})
- Activity level: {profile.activity_level}
- Goal: {profile.goal}
- Meals per day: {profile.meals_per_day}
- Preferred cuisine: {profile.cuisine}
- Diet type: {profile.diet_type}
- Allergies: {profile.allergies or 'None'}
- Medical conditions: {profile.medical_conditions or 'None'}
- Special notes: {profile.notes or 'None'}

Targets:
- Calories: {targets['calorie_target']}
- Protein: {targets['macros']['protein_g']} g
- Fat: {targets['macros']['fat_g']} g
- Carbs: {targets['macros']['carbs_g']} g

Rules:
- Keep recommendations realistic and budget-conscious.
- Avoid foods that conflict with allergies/medical conditions.
- Include a sample meal plan for one day.
- Mention if medical advice is needed for any condition.
- Include meal timing and simple practical swaps.
- Include shopping notes that help with budget and meal prep.
- Keep the JSON compact and valid.
""".strip()


def build_food_image_prompt(profile: DietProfile) -> str:
    """Build prompt for food image vision analysis."""
    return f"""
Analyze this food image and provide nutritional estimates.
Return STRICT JSON only with keys:
food_name, confidence, portion_assessment, estimated_calories, macro_estimate, micronutrient_estimate, health_notes, safer_swaps, limitations.

User context:
- Diet type: {profile.diet_type}
- Goal: {profile.goal}
- Allergies: {profile.allergies or 'None'}
- Medical conditions: {profile.medical_conditions or 'None'}

Rules:
- Identify the food items visible
- Estimate portion size and calories
- Provide macro breakdown (protein, carbs, fat in grams)
- Note key micronutrients
- Suggest healthier swaps if relevant
- Mention analysis limitations
""".strip()


def extract_json_block(text: str) -> dict[str, Any]:
    candidate = text.strip()
    match = re.search(r"```json\s*(\{[^\}]*\})\s*```", candidate, re.S)
    if match:
        candidate = match.group(1)
    else:
        match = re.search(r"\{.*\}", candidate, re.S)
        if match:
            candidate = match.group(0)
    return json.loads(candidate)


@st.cache_resource(show_spinner="Loading Groq client …")
def groq_headers(api_key: str) -> dict[str, str]:
    return {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json",
    }


def call_groq(profile: DietProfile, bmi: float, bmi_category: str, targets: dict[str, Any], api_key: str) -> dict[str, Any] | None:
    if not api_key:
        return None

    payload = {
        "model": DEFAULT_MODEL,
        "temperature": 0.4,
        "messages": [
            {
                "role": "system",
                "content": "You are a precise nutrition coach that returns valid JSON only.",
            },
            {
                "role": "user",
                "content": build_prompt(profile, bmi, bmi_category, targets),
            },
        ],
    }

    response = requests.post(
        GROQ_API_URL,
        headers=groq_headers(api_key),
        json=payload,
        timeout=90,
    )
    response.raise_for_status()
    data = response.json()
    content = data["choices"][0]["message"]["content"]
    return extract_json_block(content)


def call_food_vision(profile: DietProfile, food_image: Any, api_key: str) -> dict[str, Any] | None:
    """Call Groq vision API to analyze food image."""
    if not api_key or not food_image:
        return None
    
    import base64
    
    # Convert image to base64
    image_data = food_image.getvalue()
    base64_image = base64.b64encode(image_data).decode('utf-8')
    
    payload = {
        "model": "llama-3.2-90b-vision-preview",
        "temperature": 0.3,
        "messages": [
            {
                "role": "user",
                "content": [
                    {
                        "type": "text",
                        "text": build_food_image_prompt(profile)
                    },
                    {
                        "type": "image_url",
                        "image_url": {
                            "url": f"data:image/jpeg;base64,{base64_image}"
                        }
                    }
                ]
            }
        ],
    }
    
    try:
        response = requests.post(
            GROQ_API_URL,
            headers=groq_headers(api_key),
            json=payload,
            timeout=90,
        )
        response.raise_for_status()
        data = response.json()
        content = data["choices"][0]["message"]["content"]
        return extract_json_block(content)
    except Exception:
        return None


def fallback_plan(profile: DietProfile, bmi: float, bmi_category: str, targets: dict[str, Any]) -> dict[str, Any]:
    return {
        "summary": (
            f"Based on your BMI of {bmi} ({bmi_category}), activity level, and goal, "
            f"a {targets['calorie_target']}-calorie plan with balanced meals is recommended."
        ),
        "calorie_target": targets["calorie_target"],
        "macro_breakdown": targets["macros"],
        "meal_timing": build_meal_timing(profile.meals_per_day),
        "meal_plan": [
            {
                "meal": "Breakfast",
                "items": "Oats with Greek yogurt, chia seeds, banana, and a boiled egg.",
            },
            {
                "meal": "Lunch",
                "items": "Brown rice, grilled chicken or tofu, mixed vegetables, and salad.",
            },
            {
                "meal": "Snack",
                "items": "Apple with nuts or hummus with carrots.",
            },
            {
                "meal": "Dinner",
                "items": "Whole-wheat roti or quinoa, paneer/fish/chickpeas, and steamed vegetables.",
            },
        ],
        "grocery_list": ["Oats", "Greek yogurt", "Eggs", "Rice", "Tofu", "Chicken", "Vegetables", "Fruits"],
        "hydration": "Aim for 2.5-3.5 liters of water per day unless your doctor advised otherwise.",
        "warnings": ["This is general guidance and not a substitute for medical advice."],
        "habit_tips": build_daily_habits(profile),
        "practical_swaps": build_practical_swaps(profile),
        "shopping_notes": build_affordable_shopping_notes(profile, targets),
        "daily_habits": [
            "Use a plate model: half vegetables, one-quarter protein, one-quarter carbs.",
            "Prepare snack boxes in advance to avoid impulsive food choices.",
        ],
    }


def build_food_image_prompt(profile: DietProfile) -> str:
    """Build prompt for food image vision analysis."""
    return f"""
Analyze the food in this image and provide nutritional information.
Return STRICT JSON only with keys:
food_name, confidence, portion_assessment, estimated_calories, macro_estimate, micronutrient_estimate, health_notes, safer_swaps, limitations.

User context:
- Diet type: {profile.diet_type}
- Goal: {profile.goal}
- Allergies: {profile.allergies or 'None'}
- Medical conditions: {profile.medical_conditions or 'None'}

Provide:
- food_name: Name of the food item
- confidence: High/Medium/Low confidence level
- portion_assessment: Portion size estimate
- estimated_calories: Calorie range (e.g., "350-400 kcal")
- macro_estimate: {{"protein_g": X, "carbs_g": Y, "fat_g": Z}}
- micronutrient_estimate: Key vitamins/minerals present
- health_notes: Health considerations for this food
- safer_swaps: Healthier alternatives if applicable
- limitations: Any analysis limitations or uncertainties

Keep the JSON compact and valid.
""".strip()


def call_food_vision(food_image: Any, profile: DietProfile, api_key: str) -> dict[str, Any] | None:
    """Call Groq vision API to analyze food image."""
    if not api_key or not food_image:
        return None
    
    import base64
    
    # Convert image to base64
    image_bytes = food_image.getvalue()
    base64_image = base64.b64encode(image_bytes).decode('utf-8')
    
    # Determine image format
    image_format = food_image.type.split('/')[-1] if hasattr(food_image, 'type') else 'jpeg'
    
    payload = {
        "model": VISION_MODEL,
        "temperature": 0.3,
        "messages": [
            {
                "role": "user",
                "content": [
                    {
                        "type": "text",
                        "text": build_food_image_prompt(profile)
                    },
                    {
                        "type": "image_url",
                        "image_url": {
                            "url": f"data:image/{image_format};base64,{base64_image}"
                        }
                    }
                ]
            }
        ],
    }
    
    try:
        response = requests.post(
            GROQ_API_URL,
            headers=groq_headers(api_key),
            json=payload,
            timeout=90,
        )
        response.raise_for_status()
        data = response.json()
        content = data["choices"][0]["message"]["content"]
        return extract_json_block(content)
    except Exception as exc:
        st.warning(f"Food vision analysis failed: {exc}")
        return None


def normalize_food_analysis(analysis: dict[str, Any] | None) -> dict[str, Any]:
    """Normalize food analysis results with defaults for missing fields."""
    if not analysis:
        return {}
    
    normalized = dict(analysis)
    normalized.setdefault("food_name", "Unknown food")
    normalized.setdefault("confidence", "Low")
    normalized.setdefault("portion_assessment", "Unable to assess")
    normalized.setdefault("estimated_calories", "Unknown")
    normalized.setdefault("macro_estimate", {"protein_g": 0, "carbs_g": 0, "fat_g": 0})
    normalized.setdefault("micronutrient_estimate", {})
    normalized.setdefault("health_notes", [])
    normalized.setdefault("safer_swaps", [])
    normalized.setdefault("limitations", ["Vision-based analysis is approximate"])
    
    # Ensure macro_estimate is a dict
    if not isinstance(normalized.get("macro_estimate"), dict):
        normalized["macro_estimate"] = {"protein_g": 0, "carbs_g": 0, "fat_g": 0}
    
    # Ensure lists are lists
    for key in ["health_notes", "safer_swaps", "limitations"]:
        if not isinstance(normalized.get(key), list):
            normalized[key] = []
    
    return normalized


def normalize_plan(plan: dict[str, Any], profile: DietProfile, bmi: float, bmi_category: str, targets: dict[str, Any]) -> dict[str, Any]:
    merged = dict(plan)
    merged.setdefault("meal_timing", build_meal_timing(profile.meals_per_day))
    merged.setdefault("practical_swaps", build_practical_swaps(profile))
    merged.setdefault("shopping_notes", build_affordable_shopping_notes(profile, targets))
    merged.setdefault("daily_habits", build_daily_habits(profile))
    merged.setdefault("summary", f"Personalized diet plan generated for BMI {bmi} ({bmi_category}).")
    merged.setdefault("calorie_target", targets["calorie_target"])
    merged.setdefault("macro_breakdown", targets["macros"])
    merged.setdefault("habit_tips", [
            "Build each meal around protein, vegetables, and high-fiber carbs.",
            "Keep sugary drinks and ultra-processed snacks occasional.",
            "Track portions for 1-2 weeks and adjust based on progress.",
        ])
    return merged


def normalize_food_analysis(result: dict[str, Any] | None) -> dict[str, Any]:
    """Normalize food analysis result, filling missing fields with defaults."""
    if not result:
        return {}
    
    normalized = dict(result)
    normalized.setdefault("food_name", "Unknown food")
    normalized.setdefault("confidence", "Low")
    normalized.setdefault("portion_assessment", "Unknown portion size")
    normalized.setdefault("estimated_calories", "Unable to estimate")
    normalized.setdefault("macro_estimate", {"protein_g": 0, "carbs_g": 0, "fat_g": 0})
    normalized.setdefault("micronutrient_estimate", {})
    normalized.setdefault("health_notes", [])
    normalized.setdefault("safer_swaps", [])
    normalized.setdefault("limitations", [
        "Visual analysis only",
        "Cannot detect hidden ingredients",
        "Estimates may vary from actual values"
    ])
    
    return normalized


def build_food_image_prompt(profile: DietProfile) -> str:
    """Build prompt for food image analysis."""
    return f"""
You are a nutrition analysis AI. Analyze the food in this image and return STRICT JSON only.

User context:
- Diet type: {profile.diet_type}
- Goal: {profile.goal}
- Allergies: {profile.allergies or 'None'}
- Medical conditions: {profile.medical_conditions or 'None'}

Return JSON with these keys:
food_name, confidence (Low/Medium/High), portion_assessment, estimated_calories, 
macro_estimate (dict with protein_g, carbs_g, fat_g), 
micronutrient_estimate (dict with key vitamins/minerals), 
health_notes (list), safer_swaps (list), limitations (list).

Keep responses realistic and acknowledge uncertainty.
""".strip()


def normalize_food_analysis(result: dict[str, Any] | None) -> dict[str, Any]:
    """Normalize food analysis result with defaults."""
    if not result:
        return {}
    
    normalized = dict(result)
    normalized.setdefault("food_name", "Unknown food")
    normalized.setdefault("confidence", "Low")
    normalized.setdefault("portion_assessment", "Unable to assess")
    normalized.setdefault("estimated_calories", "Unknown")
    normalized.setdefault("macro_estimate", {"protein_g": 0, "carbs_g": 0, "fat_g": 0})
    normalized.setdefault("micronutrient_estimate", {})
    normalized.setdefault("health_notes", [])
    normalized.setdefault("safer_swaps", [])
    normalized.setdefault("limitations", ["Analysis based on visual appearance only"])
    return normalized


def call_food_vision(profile: DietProfile, food_image: Any, api_key: str) -> dict[str, Any] | None:
    """Call Groq vision API to analyze food image."""
    if not api_key or not food_image:
        return None
    
    import base64
    
    # Get image bytes and encode to base64
    image_bytes = food_image.getvalue()
    base64_image = base64.b64encode(image_bytes).decode('utf-8')
    
    # Determine image type
    image_type = food_image.type if hasattr(food_image, 'type') else 'image/jpeg'
    
    payload = {
        "model": "llama-3.2-90b-vision-preview",
        "messages": [
            {
                "role": "user",
                "content": [
                    {"type": "text", "text": build_food_image_prompt(profile)},
                    {
                        "type": "image_url",
                        "image_url": {
                            "url": f"data:{image_type};base64,{base64_image}"
                        }
                    }
                ]
            }
        ],
        "temperature": 0.3,
    }
    
    try:
        response = requests.post(
            GROQ_API_URL,
            headers=groq_headers(api_key),
            json=payload,
            timeout=90,
        )
        response.raise_for_status()
        data = response.json()
        content = data["choices"][0]["message"]["content"]
        return extract_json_block(content)
    except Exception:
        return None


def render_metrics(bmi: float, bmi_category: str, targets: dict[str, Any]) -> None:
    cols = st.columns(4)
    cards = [
        ("BMI", f"{bmi}"),
        ("BMI Category", bmi_category),
        ("Daily Calories", f"{int(targets['calorie_target'])} kcal"),
        ("Protein Target", f"{int(targets['macros']['protein_g'])} g"),
    ]
    for col, (label, value) in zip(cols, cards):
        with col:
            st.markdown(
                f"<div class='metric-card'><div class='small-label'>{label}</div><p class='big-value'>{value}</p></div>",
                unsafe_allow_html=True,
            )


def render_item(item: Any, bullet_prefix: str = "- ") -> None:
    if isinstance(item, dict):
        parts = []
        if item.get("meal"):
            parts.append(str(item["meal"]))
        if item.get("time"):
            parts.append(str(item["time"]))
        if item.get("items"):
            parts.append(str(item["items"]))
        if item.get("description"):
            parts.append(str(item["description"]))
        st.write(" - ".join(parts) if parts else str(item))
    else:
        st.write(f"{bullet_prefix}{item}")


def render_section_list(items: Any, bullet_prefix: str = "- ") -> None:
    if isinstance(items, list):
        for item in items:
            render_item(item, bullet_prefix)
    elif items:
        st.write(items)


def render_list_section(title: str, items: Any, bullet_prefix: str = "- ") -> None:
    st.markdown(f"#### {title}")
    render_section_list(items, bullet_prefix)


with st.sidebar:
    st.header("Analysis Settings")
    st.caption("The Groq API key is loaded from the .env file.")
    api_key = get_api_key().strip()

    st.divider()
    st.subheader("Profile")
    age = st.number_input("Age", min_value=10, max_value=100, value=28, step=1)
    gender = st.selectbox("Gender", ["Male", "Female"])
    weight_kg = st.number_input("Weight (kg)", min_value=20.0, max_value=300.0, value=70.0, step=0.5)
    height_cm = st.number_input("Height (cm)", min_value=100.0, max_value=250.0, value=170.0, step=0.5)
    activity_level = st.selectbox("Activity level", list(ACTIVITY_MULTIPLIERS.keys()))
    goal = st.selectbox("Goal", list(GOAL_CALORIE_ADJUSTMENTS.keys()))
    meals_per_day = st.slider("Meals per day", 3, 6, 4)
    cuisine = st.selectbox("Preferred cuisine", ["Indian", "Mediterranean", "Asian", "American", "Mixed"])
    diet_type = st.selectbox("Diet type", ["Balanced", "Vegetarian", "Vegan", "High-protein", "Low-carb"])
    allergies = st.text_input("Allergies or ingredients to avoid", placeholder="e.g. peanuts, shellfish")
    medical_conditions = st.text_input("Medical conditions", placeholder="e.g. diabetes, hypertension")
    notes = st.text_area("Extra notes", placeholder="Budget, food preferences, training schedule, etc.")

    analyze = st.button("Analyze Diet Plan", width="stretch", type="primary")

st.subheader("Your Diet Snapshot")
profile = DietProfile(
    age=int(age),
    gender=gender,
    weight_kg=parse_float(weight_kg),
    height_cm=parse_float(height_cm),
    activity_level=activity_level,
    goal=goal,
    meals_per_day=int(meals_per_day),
    cuisine=cuisine,
    diet_type=diet_type,
    allergies=allergies.strip(),
    medical_conditions=medical_conditions.strip(),
    notes=notes.strip(),
)

bmi, bmi_category = calculate_bmi(profile.weight_kg, profile.height_cm)
targets = estimate_targets(profile)

summary_cols = st.columns(4)
summary_cards = [
    ("BMI", f"{bmi}"),
    ("Category", bmi_category),
    ("Calories", f"{int(targets['calorie_target'])} kcal"),
    ("Meals", f"{profile.meals_per_day}/day"),
]
for col, (label, value) in zip(summary_cols, summary_cards):
    with col:
        st.markdown(
            f"<div class='metric-card'><div class='small-label'>{label}</div><p class='big-value'>{value}</p></div>",
            unsafe_allow_html=True,
        )

# Create tabs for Meal Plan and Food Scan
plan_tab, food_tab = st.tabs(["Meal Plan", "Food Scan"])

with plan_tab:
    left_col, right_col = st.columns([1.2, 0.8], gap="large")
    
    with left_col:
        st.markdown(PANEL_OPEN, unsafe_allow_html=True)
        st.markdown("### AI Meal Plan")
        if analyze:
            with st.spinner("Generating your personalized diet plan …"):
                try:
                    ai_plan = call_groq(profile, bmi, bmi_category, targets, api_key)
                except Exception as exc:
                    ai_plan = None
                    st.warning(f"AI generation failed, so a local fallback plan is shown instead. Details: {exc}")
        else:
            ai_plan = None

        plan = normalize_plan(ai_plan or fallback_plan(profile, bmi, bmi_category, targets), profile, bmi, bmi_category, targets)

        st.success(plan.get("summary", "Personalized diet plan generated."))
        st.write("**Daily target:**", f"{int(plan.get('calorie_target', targets['calorie_target']))} kcal")

        macro = plan.get("macro_breakdown", targets["macros"])
        macro_cols = st.columns(3)
        macro_values = [
            ("Protein", macro.get("protein_g", targets["macros"]["protein_g"]), "g"),
            ("Carbs", macro.get("carbs_g", targets["macros"]["carbs_g"]), "g"),
            ("Fat", macro.get("fat_g", targets["macros"]["fat_g"]), "g"),
        ]
        for col, (label, value, unit) in zip(macro_cols, macro_values):
            with col:
                st.metric(label, f"{value} {unit}")

        st.markdown("#### Suggested Meal Plan")
        for item in plan.get("meal_plan", []):
            meal_name = item.get("meal", "Meal")
            meal_desc = item.get("items", item.get("description", ""))
            st.markdown(f"**{meal_name}**")
            st.write(meal_desc)

        render_list_section("Meal Timing", plan.get("meal_timing", []))
        render_list_section("Practical Swaps", plan.get("practical_swaps", []))

        st.markdown(PANEL_CLOSE, unsafe_allow_html=True)

    with right_col:
        st.markdown(PANEL_OPEN, unsafe_allow_html=True)
        st.markdown("### Guidance")
        render_list_section("Grocery List", plan.get("grocery_list", []))
        render_list_section("Shopping Notes", plan.get("shopping_notes", []))

        st.markdown("#### Hydration")
        st.write(plan.get("hydration", "Drink enough water throughout the day."))

        warnings = plan.get("warnings", [])
        st.markdown("#### Warnings")
        if isinstance(warnings, list):
            for warning in warnings:
                st.warning(warning)
        elif warnings:
            st.warning(str(warnings))

        render_list_section("Habit Tips", plan.get("habit_tips", []))
        render_list_section("Daily Habits", plan.get("daily_habits", []))
        st.markdown(PANEL_CLOSE, unsafe_allow_html=True)

with food_tab:
    st.markdown(PANEL_OPEN, unsafe_allow_html=True)
    st.markdown("### Food Photo Analysis")
    
    food_image = st.file_uploader(
        "Upload a clear photo of your meal",
        type=["jpg", "jpeg", "png"],
        help="Upload an image to get nutritional analysis"
    )
    
    if food_image:
        st.image(food_image, use_container_width=True)
        
        # Analyze the food image
        with st.spinner("Analyzing food image..."):
            food_analysis_result = call_food_vision(food_image, profile, api_key)
            food_analysis = normalize_food_analysis(food_analysis_result)
        
        if food_analysis:
            st.markdown("#### Analysis Results")
            
            # Food name and confidence
            st.markdown(f"**Food Item:** {food_analysis.get('food_name', 'Unknown')}")
            st.markdown(f"**Confidence:** {food_analysis.get('confidence', 'Low')}")
            
            # Portion and calories
            st.markdown(f"**Portion Assessment:** {food_analysis.get('portion_assessment', 'Unable to assess')}")
            st.markdown(f"**Estimated Calories:** {food_analysis.get('estimated_calories', 'Unknown')}")
            
            # Macros
            macro_est = food_analysis.get("macro_estimate", {})
            if macro_est:
                st.markdown("#### Macro Estimate")
                macro_cols = st.columns(3)
                macro_items = [
                    ("Protein", macro_est.get("protein_g", 0), "g"),
                    ("Carbs", macro_est.get("carbs_g", 0), "g"),
                    ("Fat", macro_est.get("fat_g", 0), "g"),
                ]
                for col, (label, value, unit) in zip(macro_cols, macro_items):
                    with col:
                        st.metric(label, f"{value} {unit}")
            
            # Micronutrients
            micro_est = food_analysis.get("micronutrient_estimate", {})
            if micro_est:
                st.markdown("#### Micronutrient Estimate")
                for nutrient, level in micro_est.items():
                    st.write(f"- **{nutrient}:** {level}")
            
            # Health notes
            health_notes = food_analysis.get("health_notes", [])
            if health_notes:
                st.markdown("#### Health Notes")
                for note in health_notes:
                    st.write(f"- {note}")
            
            # Safer swaps
            safer_swaps = food_analysis.get("safer_swaps", [])
            if safer_swaps:
                st.markdown("#### Safer Swaps")
                for swap in safer_swaps:
                    st.write(f"- {swap}")
            
            # Limitations
            limitations = food_analysis.get("limitations", [])
            if limitations:
                st.markdown("#### Analysis Limitations")
                for limitation in limitations:
                    st.write(f"- {limitation}")
    else:
        st.info("Upload a clear photo of a meal from your device to analyze it.")
    
    st.markdown(PANEL_CLOSE, unsafe_allow_html=True)

st.caption("Configure GROQ_API_KEY in the .env file to enable AI-generated recommendations.")
