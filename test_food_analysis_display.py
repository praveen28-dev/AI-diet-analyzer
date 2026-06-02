"""
Bug Condition Exploration Test for Food Image Analysis Display Fix

**Validates: Requirements 2.1, 2.2, 2.3**

This test implements Property 1: Bug Condition - Food Analysis Results Display in Wrong Tab

CRITICAL: This test MUST FAIL on unfixed code - failure confirms the bug exists.
DO NOT attempt to fix the test or the code when it fails.

The test verifies that food analysis results are rendered within the "Food Scan" tab context.
On unfixed code, this test will fail because the results are currently rendered in the "Meal Plan" tab.
"""

import ast
import re


def parse_app_structure():
    """
    Parse app.py to extract the structure of tab contexts and their content.
    Returns information about where food analysis rendering occurs.
    
    This function analyzes the Python source code to determine proper indentation
    and scope of the food analysis rendering block.
    """
    with open("app.py", "r", encoding="utf-8") as f:
        lines = f.readlines()
    
    content = ''.join(lines)
    
    # Find the tab creation line
    tabs_match = re.search(r'(\w+),\s*(\w+)\s*=\s*st\.tabs\(\["Meal Plan",\s*"Food Scan"\]\)', content)
    if not tabs_match:
        return None, None, None, None, []
    
    plan_tab_var = tabs_match.group(1)
    food_tab_var = tabs_match.group(2)
    
    # Find the "with plan_tab:" block
    plan_tab_pattern = rf'with {plan_tab_var}:'
    plan_tab_line_idx = None
    food_tab_line_idx = None
    food_analysis_line_idx = None
    
    for i, line in enumerate(lines):
        if f'with {plan_tab_var}:' in line:
            plan_tab_line_idx = i
        if f'with {food_tab_var}:' in line:
            food_tab_line_idx = i
        if '### Food Photo Analysis' in line:
            food_analysis_line_idx = i
    
    if plan_tab_line_idx is None or food_tab_line_idx is None:
        return None, None, None, None, []
    
    # Get indentation levels
    plan_tab_indent = len(lines[plan_tab_line_idx]) - len(lines[plan_tab_line_idx].lstrip())
    food_tab_indent = len(lines[food_tab_line_idx]) - len(lines[food_tab_line_idx].lstrip())
    
    # Expected indentation for content INSIDE the plan_tab context
    expected_plan_content_indent = plan_tab_indent + 4
    
    # Expected indentation for content INSIDE the food_tab context
    expected_food_content_indent = food_tab_indent + 4
    
    # Check if food analysis rendering is inside plan_tab scope
    # (between plan_tab line and food_tab line, with proper indentation)
    if food_analysis_line_idx is not None:
        food_analysis_indent = len(lines[food_analysis_line_idx]) - len(lines[food_analysis_line_idx].lstrip())
        
        is_between_tabs = plan_tab_line_idx < food_analysis_line_idx < food_tab_line_idx
        is_after_food_tab = food_analysis_line_idx > food_tab_line_idx
        
        # Food analysis is in plan_tab if it's between the tabs and properly indented
        food_analysis_in_plan_tab = is_between_tabs and food_analysis_indent >= expected_plan_content_indent
        
        # Food analysis is in food_tab if it's after food_tab and properly indented
        food_analysis_in_food_tab = is_after_food_tab and food_analysis_indent >= expected_food_content_indent
        
        return (
            food_analysis_in_plan_tab, 
            food_analysis_in_food_tab, 
            plan_tab_var, 
            food_tab_var,
            [plan_tab_line_idx, food_tab_line_idx, food_analysis_line_idx, 
             plan_tab_indent, food_tab_indent, food_analysis_indent]
        )
    
    return False, False, plan_tab_var, food_tab_var, []


# This function is no longer needed with the new parsing approach


def test_food_analysis_renders_in_food_scan_tab():
    """
    Property 1: Bug Condition - Food Analysis Results Display in Correct Tab
    
    **Validates: Requirements 2.1, 2.2, 2.3**
    
    Test that when a food image is uploaded and analyzed, the food analysis results
    (food_name, confidence, portion_assessment, estimated_calories, macro_estimate,
    micronutrient_estimate, health_notes, safer_swaps, limitations) are rendered
    within the "Food Scan" tab context.
    
    CRITICAL: This test MUST FAIL on unfixed code.
    
    Expected counterexample on unfixed code:
    "Food analysis section '### Food Photo Analysis' appears inside 'Meal Plan' tab 
    HTML structure instead of 'Food Scan' tab"
    """
    result = parse_app_structure()
    
    if len(result) != 5:
        assert False, "Could not parse tab structure from app.py"
    
    food_analysis_in_plan_tab, food_analysis_in_food_tab, plan_tab_var, food_tab_var, debug_info = result
    
    # Print diagnostic information
    print(f"\n=== Bug Condition Exploration Test ===")
    print(f"Plan tab variable: {plan_tab_var}")
    print(f"Food tab variable: {food_tab_var}")
    
    if debug_info:
        plan_line, food_line, analysis_line, plan_indent, food_indent, analysis_indent = debug_info
        print(f"\nLine numbers:")
        print(f"  'with {plan_tab_var}:' at line {plan_line + 1} (indent: {plan_indent})")
        print(f"  'with {food_tab_var}:' at line {food_line + 1} (indent: {food_indent})")
        print(f"  '### Food Photo Analysis' at line {analysis_line + 1} (indent: {analysis_indent})")
        print(f"\nScope analysis:")
        print(f"  Food analysis is between plan_tab and food_tab: {plan_line < analysis_line < food_line}")
        print(f"  Food analysis is after food_tab: {analysis_line > food_line}")
    
    print(f"\nFood analysis rendering found in 'Meal Plan' tab context: {food_analysis_in_plan_tab}")
    print(f"Food analysis rendering found in 'Food Scan' tab context: {food_analysis_in_food_tab}")
    
    if food_analysis_in_plan_tab:
        print(f"\n❌ COUNTEREXAMPLE FOUND:")
        print(f"   Food analysis section '### Food Photo Analysis' appears inside")
        print(f"   '{plan_tab_var}' (Meal Plan tab) context instead of '{food_tab_var}' (Food Scan tab)")
        print(f"   Line {debug_info[2] + 1} is between the plan_tab and food_tab definitions,")
        print(f"   making it part of the plan_tab rendering scope.")
    
    # ASSERTION: Food analysis rendering should be in food_tab, NOT in plan_tab
    # This encodes the EXPECTED behavior (will fail on unfixed code, confirming the bug)
    assert not food_analysis_in_plan_tab, (
        f"Bug confirmed: Food analysis rendering found in '{plan_tab_var}' (Meal Plan tab) "
        f"context instead of '{food_tab_var}' (Food Scan tab). "
        f"The '### Food Photo Analysis' section at line {debug_info[2] + 1 if debug_info else 'unknown'} "
        f"is incorrectly scoped within the 'with {plan_tab_var}:' context. "
        f"It appears between the plan_tab definition (line {debug_info[0] + 1 if debug_info else 'unknown'}) "
        f"and the food_tab definition (line {debug_info[1] + 1 if debug_info else 'unknown'})."
    )
    
    assert food_analysis_in_food_tab, (
        f"Bug confirmed: Food analysis rendering NOT found in '{food_tab_var}' (Food Scan tab) context. "
        f"Expected to find food analysis results (food_name, confidence, portion_assessment, "
        f"estimated_calories, macro_estimate, etc.) rendered within the 'with {food_tab_var}:' context. "
        f"The '### Food Photo Analysis' section is at line {debug_info[2] + 1 if debug_info else 'unknown'}, "
        f"but the 'with {food_tab_var}:' block starts at line {debug_info[1] + 1 if debug_info else 'unknown'}."
    )
    
    print(f"\n✅ TEST PASSED: Food analysis results are correctly rendered in 'Food Scan' tab")


if __name__ == "__main__":
    # Allow running the test directly
    test_food_analysis_renders_in_food_scan_tab()
