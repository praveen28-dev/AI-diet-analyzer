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
    "Muscle gain": 300,
}


st.set_page_config(page_title="AI Diet Analyzer", page_icon="🥗", layout="wide")

st.markdown(
    """
    <style>
        .hero {
            padding: 1.2rem 1.4rem;
            border-radius: 18px;
            background: linear-gradient(135deg, #0f172a 0%, #1e293b 55%, #0f766e 100%);
            color: #f8fafc;
            box-shadow: 0 12px 32px rgba(15, 23, 42, 0.25);
            margin-bottom: 1rem;
        }
        .hero h1 { margin: 0; font-size: 2.1rem; }
        .hero p { margin: 0.35rem 0 0; color: #dbeafe; }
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
    if profile.goal == "Muscle gain":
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


def build_prompt(profile: DietProfile, bmi: float, bmi_category: str, targets: dict[str, Any]) -> str:
    return f"""
You are a certified nutrition assistant. Create a practical, healthy diet plan.
Return STRICT JSON only with keys:
summary, calorie_target, macro_breakdown, meal_plan, grocery_list, hydration, warnings, habit_tips.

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
- Keep the JSON compact and valid.
""".strip()


def extract_json_block(text: str) -> dict[str, Any]:
    candidate = text.strip()
    match = re.search(r"```json\s*(\{.*?\})\s*```", candidate, re.S)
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


def fallback_plan(profile: DietProfile, bmi: float, bmi_category: str, targets: dict[str, Any]) -> dict[str, Any]:
    return {
        "summary": (
            f"Based on your BMI of {bmi} ({bmi_category}), activity level, and goal, "
            f"a {targets['calorie_target']}-calorie plan with balanced meals is recommended."
        ),
        "calorie_target": targets["calorie_target"],
        "macro_breakdown": targets["macros"],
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
        "habit_tips": [
            "Build each meal around protein, vegetables, and high-fiber carbs.",
            "Keep sugary drinks and ultra-processed snacks occasional.",
            "Track portions for 1-2 weeks and adjust based on progress.",
        ],
    }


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

    analyze = st.button("Analyze Diet Plan", use_container_width=True, type="primary")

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
render_metrics(bmi, bmi_category, targets)

left_col, right_col = st.columns([1.2, 0.8], gap="large")

with left_col:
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

    plan = ai_plan or fallback_plan(profile, bmi, bmi_category, targets)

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

with right_col:
    st.markdown("### Guidance")
    st.markdown("#### Grocery List")
    grocery_list = plan.get("grocery_list", [])
    if isinstance(grocery_list, list):
        for item in grocery_list:
            st.write(f"- {item}")
    else:
        st.write(grocery_list)

    st.markdown("#### Hydration")
    st.write(plan.get("hydration", "Drink enough water throughout the day."))

    warnings = plan.get("warnings", [])
    st.markdown("#### Warnings")
    if isinstance(warnings, list):
        for warning in warnings:
            st.warning(warning)
    elif warnings:
        st.warning(str(warnings))

    tips = plan.get("habit_tips", [])
    st.markdown("#### Habit Tips")
    if isinstance(tips, list):
        for tip in tips:
            st.write(f"- {tip}")
    elif tips:
        st.write(tips)

st.caption("Configure GROQ_API_KEY in the .env file to enable AI-generated recommendations.")
