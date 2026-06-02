"""
Property-based tests for input validation.

This module contains property-based tests using Hypothesis to verify that
validators correctly handle boundary conditions across the full range of
valid and invalid inputs.
"""

import re
import pytest
from hypothesis import given, strategies as st, settings

from utils.validators import (
    validate_age,
    validate_weight,
    validate_height,
    validate_meals_per_day,
)
from config import (
    MIN_AGE,
    MAX_AGE,
    MIN_WEIGHT_KG,
    MAX_WEIGHT_KG,
    MIN_HEIGHT_CM,
    MAX_HEIGHT_CM,
    MIN_MEALS_PER_DAY,
    MAX_MEALS_PER_DAY,
)


# ============================================================================
# Property 5: Age Validation Boundary Correctness
# ============================================================================

@settings(max_examples=100)
@given(st.integers(min_value=MIN_AGE, max_value=MAX_AGE))
def test_age_validation_accepts_valid_range(age):
    """**Validates: Requirements 1.1, 12.1**
    
    Property 5: Age Validation Boundary Correctness
    
    For any integer age value within the valid range [MIN_AGE, MAX_AGE],
    the age validator SHALL return (True, "").
    """
    is_valid, error_message = validate_age(age)
    assert is_valid is True, f"Expected valid age {age} to be accepted"
    assert error_message == "", f"Expected empty error message for valid age {age}, got: {error_message}"


@settings(max_examples=100)
@given(st.integers(max_value=MIN_AGE - 1))
def test_age_validation_rejects_below_minimum(age):
    """**Validates: Requirements 1.1, 12.2**
    
    Property 5: Age Validation Boundary Correctness
    
    For any integer age value below MIN_AGE, the age validator SHALL return
    (False, non-empty error message).
    """
    is_valid, error_message = validate_age(age)
    assert is_valid is False, f"Expected invalid age {age} (< {MIN_AGE}) to be rejected"
    assert error_message != "", f"Expected non-empty error message for invalid age {age}"
    assert isinstance(error_message, str), "Error message must be a string"


@settings(max_examples=100)
@given(st.integers(min_value=MAX_AGE + 1))
def test_age_validation_rejects_above_maximum(age):
    """**Validates: Requirements 1.1, 12.2**
    
    Property 5: Age Validation Boundary Correctness
    
    For any integer age value above MAX_AGE, the age validator SHALL return
    (False, non-empty error message).
    """
    is_valid, error_message = validate_age(age)
    assert is_valid is False, f"Expected invalid age {age} (> {MAX_AGE}) to be rejected"
    assert error_message != "", f"Expected non-empty error message for invalid age {age}"
    assert isinstance(error_message, str), "Error message must be a string"


# ============================================================================
# Property 6: Weight Validation Boundary Correctness
# ============================================================================

@settings(max_examples=100)
@given(st.floats(min_value=MIN_WEIGHT_KG, max_value=MAX_WEIGHT_KG, allow_nan=False, allow_infinity=False))
def test_weight_validation_accepts_valid_range(weight):
    """**Validates: Requirements 1.2, 12.3**
    
    Property 6: Weight Validation Boundary Correctness
    
    For any float weight value within the valid range [MIN_WEIGHT_KG, MAX_WEIGHT_KG],
    the weight validator SHALL return (True, "").
    """
    is_valid, error_message = validate_weight(weight)
    assert is_valid is True, f"Expected valid weight {weight} to be accepted"
    assert error_message == "", f"Expected empty error message for valid weight {weight}, got: {error_message}"


@settings(max_examples=100)
@given(st.floats(max_value=MIN_WEIGHT_KG - 0.1, allow_nan=False, allow_infinity=False))
def test_weight_validation_rejects_below_minimum(weight):
    """**Validates: Requirements 1.2, 12.4**
    
    Property 6: Weight Validation Boundary Correctness
    
    For any float weight value below MIN_WEIGHT_KG, the weight validator SHALL return
    (False, non-empty error message).
    """
    is_valid, error_message = validate_weight(weight)
    assert is_valid is False, f"Expected invalid weight {weight} (< {MIN_WEIGHT_KG}) to be rejected"
    assert error_message != "", f"Expected non-empty error message for invalid weight {weight}"
    assert isinstance(error_message, str), "Error message must be a string"


@settings(max_examples=100)
@given(st.floats(min_value=MAX_WEIGHT_KG + 0.1, allow_nan=False, allow_infinity=False))
def test_weight_validation_rejects_above_maximum(weight):
    """**Validates: Requirements 1.2, 12.4**
    
    Property 6: Weight Validation Boundary Correctness
    
    For any float weight value above MAX_WEIGHT_KG, the weight validator SHALL return
    (False, non-empty error message).
    """
    is_valid, error_message = validate_weight(weight)
    assert is_valid is False, f"Expected invalid weight {weight} (> {MAX_WEIGHT_KG}) to be rejected"
    assert error_message != "", f"Expected non-empty error message for invalid weight {weight}"
    assert isinstance(error_message, str), "Error message must be a string"


# ============================================================================
# Property 7: Height Validation Boundary Correctness
# ============================================================================

@settings(max_examples=100)
@given(st.floats(min_value=MIN_HEIGHT_CM, max_value=MAX_HEIGHT_CM, allow_nan=False, allow_infinity=False))
def test_height_validation_accepts_valid_range(height):
    """**Validates: Requirements 1.3, 12.5**
    
    Property 7: Height Validation Boundary Correctness
    
    For any float height value within the valid range [MIN_HEIGHT_CM, MAX_HEIGHT_CM],
    the height validator SHALL return (True, "").
    """
    is_valid, error_message = validate_height(height)
    assert is_valid is True, f"Expected valid height {height} to be accepted"
    assert error_message == "", f"Expected empty error message for valid height {height}, got: {error_message}"


@settings(max_examples=100)
@given(st.floats(max_value=MIN_HEIGHT_CM - 0.1, allow_nan=False, allow_infinity=False))
def test_height_validation_rejects_below_minimum(height):
    """**Validates: Requirements 1.3, 12.6**
    
    Property 7: Height Validation Boundary Correctness
    
    For any float height value below MIN_HEIGHT_CM, the height validator SHALL return
    (False, non-empty error message).
    """
    is_valid, error_message = validate_height(height)
    assert is_valid is False, f"Expected invalid height {height} (< {MIN_HEIGHT_CM}) to be rejected"
    assert error_message != "", f"Expected non-empty error message for invalid height {height}"
    assert isinstance(error_message, str), "Error message must be a string"


@settings(max_examples=100)
@given(st.floats(min_value=MAX_HEIGHT_CM + 0.1, allow_nan=False, allow_infinity=False))
def test_height_validation_rejects_above_maximum(height):
    """**Validates: Requirements 1.3, 12.6**
    
    Property 7: Height Validation Boundary Correctness
    
    For any float height value above MAX_HEIGHT_CM, the height validator SHALL return
    (False, non-empty error message).
    """
    is_valid, error_message = validate_height(height)
    assert is_valid is False, f"Expected invalid height {height} (> {MAX_HEIGHT_CM}) to be rejected"
    assert error_message != "", f"Expected non-empty error message for invalid height {height}"
    assert isinstance(error_message, str), "Error message must be a string"


# ============================================================================
# Property 8: Meals Per Day Validation Boundary Correctness
# ============================================================================

@settings(max_examples=100)
@given(st.integers(min_value=MIN_MEALS_PER_DAY, max_value=MAX_MEALS_PER_DAY))
def test_meals_per_day_validation_accepts_valid_range(meals):
    """**Validates: Requirements 1.4, 12.1-12.6**
    
    Property 8: Meals Per Day Validation Boundary Correctness
    
    For any integer meals_per_day value within the valid range [MIN_MEALS_PER_DAY, MAX_MEALS_PER_DAY],
    the meals_per_day validator SHALL return (True, "").
    """
    is_valid, error_message = validate_meals_per_day(meals)
    assert is_valid is True, f"Expected valid meals_per_day {meals} to be accepted"
    assert error_message == "", f"Expected empty error message for valid meals_per_day {meals}, got: {error_message}"


@settings(max_examples=100)
@given(st.integers(max_value=MIN_MEALS_PER_DAY - 1))
def test_meals_per_day_validation_rejects_below_minimum(meals):
    """**Validates: Requirements 1.4, 12.1-12.6**
    
    Property 8: Meals Per Day Validation Boundary Correctness
    
    For any integer meals_per_day value below MIN_MEALS_PER_DAY, the meals_per_day
    validator SHALL return (False, non-empty error message).
    """
    is_valid, error_message = validate_meals_per_day(meals)
    assert is_valid is False, f"Expected invalid meals_per_day {meals} (< {MIN_MEALS_PER_DAY}) to be rejected"
    assert error_message != "", f"Expected non-empty error message for invalid meals_per_day {meals}"
    assert isinstance(error_message, str), "Error message must be a string"


@settings(max_examples=100)
@given(st.integers(min_value=MAX_MEALS_PER_DAY + 1))
def test_meals_per_day_validation_rejects_above_maximum(meals):
    """**Validates: Requirements 1.4, 12.1-12.6**
    
    Property 8: Meals Per Day Validation Boundary Correctness
    
    For any integer meals_per_day value above MAX_MEALS_PER_DAY, the meals_per_day
    validator SHALL return (False, non-empty error message).
    """
    is_valid, error_message = validate_meals_per_day(meals)
    assert is_valid is False, f"Expected invalid meals_per_day {meals} (> {MAX_MEALS_PER_DAY}) to be rejected"
    assert error_message != "", f"Expected non-empty error message for invalid meals_per_day {meals}"
    assert isinstance(error_message, str), "Error message must be a string"


# ============================================================================
# Property 9: Input Sanitization Removes Dangerous Content
# ============================================================================

from utils.validators import sanitize_text_input


def generate_dangerous_text():
    """Generate text containing dangerous patterns like script tags and SQL injection."""
    # Script tag patterns
    script_patterns = [
        "<script>alert('xss')</script>",
        "<SCRIPT>malicious()</SCRIPT>",
        "<script src='bad.js'></script>",
        "<script type='text/javascript'>evil()</script>",
    ]
    
    # SQL injection patterns
    sql_patterns = [
        "'; DROP TABLE users; --",
        "' OR '1'='1",
        "admin'--",
        "1' UNION SELECT * FROM passwords--",
        "'; DELETE FROM data; --",
        "' OR 1=1--",
        "/* comment */ SELECT",
        "*/ DROP TABLE",
        "'; INSERT INTO admin",
        "'; UPDATE users SET",
    ]
    
    # HTML tag patterns
    html_patterns = [
        "<img src=x onerror='alert(1)'>",
        "<iframe src='evil.com'></iframe>",
        "<object data='malicious.swf'>",
    ]
    
    # Combine all patterns
    all_patterns = script_patterns + sql_patterns + html_patterns
    
    return st.sampled_from(all_patterns)


@settings(max_examples=100)
@given(dangerous_text=generate_dangerous_text())
def test_sanitization_removes_script_tags(dangerous_text):
    """**Validates: Requirements 1.5, 12.7, 12.8**
    
    Property 9: Input Sanitization Removes Dangerous Content
    
    For any string input containing script tags (<script>, </script>), the
    sanitize_text_input function SHALL return a string that does not contain
    these patterns.
    """
    sanitized = sanitize_text_input(dangerous_text)
    
    # Assert script tags are removed
    assert "<script>" not in sanitized.lower(), f"Script tag found in sanitized output: {sanitized}"
    assert "</script>" not in sanitized.lower(), f"Script closing tag found in sanitized output: {sanitized}"


@settings(max_examples=100)
@given(dangerous_text=generate_dangerous_text())
def test_sanitization_removes_sql_injection_patterns(dangerous_text):
    """**Validates: Requirements 1.5, 12.7, 12.8**
    
    Property 9: Input Sanitization Removes Dangerous Content
    
    For any string input containing SQL injection patterns ('; DROP, --, /*, */),
    the sanitize_text_input function SHALL return a string that does not contain
    these dangerous comment and statement-starting patterns.
    """
    sanitized = sanitize_text_input(dangerous_text)
    
    # Assert SQL comment patterns are removed
    assert "--" not in sanitized, f"SQL comment '--' found in sanitized output: {sanitized}"
    assert "/*" not in sanitized, f"SQL comment '/*' found in sanitized output: {sanitized}"
    assert "*/" not in sanitized, f"SQL comment '*/' found in sanitized output: {sanitized}"
    
    # Check for SQL statement starters that begin with '; (quote-semicolon pattern)
    # These are the patterns the sanitizer specifically targets
    dangerous_starters = [
        r"';\s*drop\s+",
        r"';\s*delete\s+from\s+",
        r"';\s*insert\s+into\s+",
        r"';\s*update\s+",
    ]
    
    for pattern in dangerous_starters:
        matches = re.search(pattern, sanitized, re.IGNORECASE)
        assert matches is None, f"SQL injection starter pattern '{pattern}' found in sanitized output: {sanitized}"


@settings(max_examples=100)
@given(dangerous_text=generate_dangerous_text())
def test_sanitization_removes_html_tags(dangerous_text):
    """**Validates: Requirements 1.5, 12.7, 12.8**
    
    Property 9: Input Sanitization Removes Dangerous Content
    
    For any string input containing HTML tags, the sanitize_text_input function
    SHALL return a string that does not contain HTML tag patterns.
    """
    sanitized = sanitize_text_input(dangerous_text)
    
    # Assert HTML-like tags are removed (basic check for < and > patterns)
    # After sanitization, there should be no HTML tags
    tag_pattern = re.compile(r'<[^>]+>')
    matches = tag_pattern.findall(sanitized)
    
    assert len(matches) == 0, f"HTML tags found in sanitized output: {matches}"


@settings(max_examples=100)
@given(text=st.text(min_size=1001, max_size=2000))
def test_sanitization_enforces_length_limit(text):
    """**Validates: Requirements 1.5, 12.7, 12.8**
    
    Property 9: Input Sanitization Removes Dangerous Content
    
    For any string input exceeding 1000 characters, the sanitize_text_input
    function SHALL return a string with at most 1000 characters.
    """
    sanitized = sanitize_text_input(text)
    
    assert len(sanitized) <= 1000, f"Sanitized text exceeds 1000 characters: {len(sanitized)} characters"


@settings(max_examples=100)
@given(safe_text=st.text(alphabet=st.characters(whitelist_categories=("Lu", "Ll", "Nd", "Zs"), whitelist_characters=" .,!?"), min_size=1, max_size=500))
def test_sanitization_preserves_safe_text(safe_text):
    """**Validates: Requirements 1.5, 12.7, 12.8**
    
    Property 9: Input Sanitization Removes Dangerous Content
    
    For any string input containing only safe characters (letters, numbers,
    basic punctuation), the sanitize_text_input function SHALL preserve the text.
    """
    sanitized = sanitize_text_input(safe_text)
    
    # Safe text should be mostly preserved (allow for stripping whitespace)
    assert sanitized.strip() == safe_text.strip() or sanitized == safe_text.strip(), \
        f"Safe text was modified: original='{safe_text}', sanitized='{sanitized}'"


@settings(max_examples=100)
@given(
    prefix=st.text(alphabet=st.characters(whitelist_categories=("Lu", "Ll")), min_size=5, max_size=20),
    dangerous_pattern=st.sampled_from(["<script>", "'; DROP TABLE", "--", "/*", "*/"]),
    suffix=st.text(alphabet=st.characters(whitelist_categories=("Lu", "Ll")), min_size=5, max_size=20)
)
def test_sanitization_with_mixed_content(prefix, dangerous_pattern, suffix):
    """**Validates: Requirements 1.5, 12.7, 12.8**
    
    Property 9: Input Sanitization Removes Dangerous Content
    
    For any string input containing both safe text and dangerous patterns,
    the sanitize_text_input function SHALL remove only the dangerous patterns
    while preserving the safe portions.
    """
    mixed_text = f"{prefix}{dangerous_pattern}{suffix}"
    sanitized = sanitize_text_input(mixed_text)
    
    # The dangerous pattern should be removed
    if dangerous_pattern.lower() in ["<script>"]:
        assert "<script>" not in sanitized.lower()
    elif "';" in dangerous_pattern and "drop" in dangerous_pattern.lower():
        assert re.search(r"';\s*drop", sanitized, re.IGNORECASE) is None
    elif dangerous_pattern in ["--", "/*", "*/"]:
        assert dangerous_pattern not in sanitized
    
    # The safe portions should remain (allowing for possible spacing changes)
    # At minimum, we should have some content from the prefix and suffix
    assert len(sanitized) > 0, "Sanitization removed all content including safe text"


@settings(max_examples=100)
@given(text=st.text(alphabet=st.characters(blacklist_characters="<>'/;-*"), min_size=1, max_size=500))
def test_sanitization_returns_string(text):
    """**Validates: Requirements 1.5, 12.7, 12.8**
    
    Property 9: Input Sanitization Removes Dangerous Content
    
    For any string input, the sanitize_text_input function SHALL always
    return a string (never None or other type).
    """
    sanitized = sanitize_text_input(text)
    
    assert isinstance(sanitized, str), f"Expected string output, got {type(sanitized)}"


# ============================================================================
# Unit Tests for Specific Edge Cases
# ============================================================================

def test_age_exactly_at_minimum_boundary():
    """**Validates: Requirements 12.1**
    
    Test that age exactly at the minimum boundary (10) is accepted.
    """
    is_valid, error_message = validate_age(MIN_AGE)
    assert is_valid is True, f"Expected age {MIN_AGE} (minimum boundary) to be accepted"
    assert error_message == "", f"Expected empty error message for age {MIN_AGE}"


def test_age_exactly_at_maximum_boundary():
    """**Validates: Requirements 12.1**
    
    Test that age exactly at the maximum boundary (100) is accepted.
    """
    is_valid, error_message = validate_age(MAX_AGE)
    assert is_valid is True, f"Expected age {MAX_AGE} (maximum boundary) to be accepted"
    assert error_message == "", f"Expected empty error message for age {MAX_AGE}"


def test_weight_exactly_at_minimum_boundary():
    """**Validates: Requirements 12.3**
    
    Test that weight exactly at the minimum boundary (20.0 kg) is accepted.
    """
    is_valid, error_message = validate_weight(MIN_WEIGHT_KG)
    assert is_valid is True, f"Expected weight {MIN_WEIGHT_KG} (minimum boundary) to be accepted"
    assert error_message == "", f"Expected empty error message for weight {MIN_WEIGHT_KG}"


def test_weight_exactly_at_maximum_boundary():
    """**Validates: Requirements 12.3**
    
    Test that weight exactly at the maximum boundary (300.0 kg) is accepted.
    """
    is_valid, error_message = validate_weight(MAX_WEIGHT_KG)
    assert is_valid is True, f"Expected weight {MAX_WEIGHT_KG} (maximum boundary) to be accepted"
    assert error_message == "", f"Expected empty error message for weight {MAX_WEIGHT_KG}"


def test_height_exactly_at_minimum_boundary():
    """**Validates: Requirements 12.5**
    
    Test that height exactly at the minimum boundary (100.0 cm) is accepted.
    """
    is_valid, error_message = validate_height(MIN_HEIGHT_CM)
    assert is_valid is True, f"Expected height {MIN_HEIGHT_CM} (minimum boundary) to be accepted"
    assert error_message == "", f"Expected empty error message for height {MIN_HEIGHT_CM}"


def test_height_exactly_at_maximum_boundary():
    """**Validates: Requirements 12.5**
    
    Test that height exactly at the maximum boundary (250.0 cm) is accepted.
    """
    is_valid, error_message = validate_height(MAX_HEIGHT_CM)
    assert is_valid is True, f"Expected height {MAX_HEIGHT_CM} (maximum boundary) to be accepted"
    assert error_message == "", f"Expected empty error message for height {MAX_HEIGHT_CM}"


def test_empty_string_sanitization():
    """**Validates: Requirements 12.1-12.6**
    
    Test that empty string input is handled correctly by sanitization.
    Empty string should return empty string.
    """
    sanitized = sanitize_text_input("")
    assert sanitized == "", f"Expected empty string to return empty string, got: '{sanitized}'"
    assert isinstance(sanitized, str), "Expected string type for empty input"
