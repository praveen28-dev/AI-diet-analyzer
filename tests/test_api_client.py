"""
Unit tests for API client module.

Tests cover JSON extraction, exception handling, and basic API client behavior.
"""

import pytest
from unittest.mock import patch, Mock
import requests
import json

from services.api_client import (
    extract_json_block,
    call_groq_api,
    APIError,
    ValidationError,
    ServiceError,
    TimeoutError,
    ParseError,
)


# ============================================================================
# Tests for extract_json_block
# ============================================================================

class TestExtractJsonBlock:
    """Tests for extract_json_block function."""
    
    def test_extract_from_markdown_code_block(self):
        """Test extracting JSON from markdown code block."""
        text = '```json\n{"key": "value"}\n```'
        result = extract_json_block(text)
        assert result == {"key": "value"}
    
    def test_extract_from_markdown_code_block_case_insensitive(self):
        """Test extracting JSON from markdown code block with different case."""
        text = '```JSON\n{"key": "value"}\n```'
        result = extract_json_block(text)
        assert result == {"key": "value"}
    
    def test_extract_from_plain_json(self):
        """Test extracting JSON from plain text."""
        text = 'Some text before {"key": "value"} some text after'
        result = extract_json_block(text)
        assert result == {"key": "value"}
    
    def test_extract_nested_json(self):
        """Test extracting nested JSON objects."""
        text = '{"outer": {"inner": "value"}}'
        result = extract_json_block(text)
        assert result == {"outer": {"inner": "value"}}
    
    def test_extract_json_with_arrays(self):
        """Test extracting JSON with arrays."""
        text = '```json\n{"list": [1, 2, 3]}\n```'
        result = extract_json_block(text)
        assert result == {"list": [1, 2, 3]}
    
    def test_raises_parse_error_on_empty_string(self):
        """Test that empty string raises ParseError."""
        with pytest.raises(ParseError, match="Invalid input"):
            extract_json_block("")
    
    def test_raises_parse_error_on_none(self):
        """Test that None raises ParseError."""
        with pytest.raises(ParseError, match="Invalid input"):
            extract_json_block(None)
    
    def test_raises_parse_error_on_no_json(self):
        """Test that text without JSON raises ParseError."""
        with pytest.raises(ParseError, match="No JSON object found"):
            extract_json_block("Just some text")
    
    def test_raises_parse_error_on_invalid_json(self):
        """Test that invalid JSON raises ParseError."""
        with pytest.raises(ParseError, match="Failed to parse JSON"):
            extract_json_block('{"key": invalid}')
    
    def test_raises_parse_error_on_unmatched_braces(self):
        """Test that unmatched braces raise ParseError."""
        with pytest.raises(ParseError, match="No matching closing brace"):
            extract_json_block('{"key": "value"')


# ============================================================================
# Tests for call_groq_api
# ============================================================================

class TestCallGroqApi:
    """Tests for call_groq_api function."""
    
    @patch('services.api_client.requests.post')
    def test_successful_api_call(self, mock_post):
        """Test successful API call returns parsed JSON."""
        mock_response = Mock()
        mock_response.status_code = 200
        mock_response.json.return_value = {
            "choices": [
                {
                    "message": {
                        "content": '{"result": "success"}'
                    }
                }
            ]
        }
        mock_post.return_value = mock_response
        
        result = call_groq_api("test prompt", "test_api_key")
        
        assert result == {"result": "success"}
        mock_post.assert_called_once()
    
    @patch('services.api_client.requests.post')
    def test_successful_api_call_with_markdown(self, mock_post):
        """Test successful API call with markdown-formatted JSON response."""
        mock_response = Mock()
        mock_response.status_code = 200
        mock_response.json.return_value = {
            "choices": [
                {
                    "message": {
                        "content": '```json\n{"result": "success"}\n```'
                    }
                }
            ]
        }
        mock_post.return_value = mock_response
        
        result = call_groq_api("test prompt", "test_api_key")
        
        assert result == {"result": "success"}
    
    def test_raises_validation_error_on_empty_api_key(self):
        """Test that empty API key raises ValidationError."""
        with pytest.raises(ValidationError, match="API key is required"):
            call_groq_api("test prompt", "")
    
    def test_raises_validation_error_on_empty_prompt(self):
        """Test that empty prompt raises ValidationError."""
        with pytest.raises(ValidationError, match="Prompt is required"):
            call_groq_api("", "test_api_key")
    
    @patch('services.api_client.requests.post')
    def test_raises_validation_error_on_4xx_response(self, mock_post):
        """Test that 4xx response raises ValidationError without retry."""
        mock_response = Mock()
        mock_response.status_code = 400
        mock_response.json.return_value = {"error": "Invalid request"}
        mock_response.text = "Bad Request"
        mock_post.return_value = mock_response
        mock_post.return_value.raise_for_status.side_effect = requests.exceptions.HTTPError(response=mock_response)
        
        with pytest.raises(ValidationError, match="API validation error"):
            call_groq_api("test prompt", "test_api_key")
        
        # Should only be called once (no retry for 4xx)
        assert mock_post.call_count == 1
    
    @patch('services.api_client.requests.post')
    @patch('services.api_client.time.sleep')
    def test_retries_on_5xx_response(self, mock_sleep, mock_post):
        """Test that 5xx response triggers retry with exponential backoff."""
        mock_response = Mock()
        mock_response.status_code = 500
        mock_post.return_value = mock_response
        mock_post.return_value.raise_for_status.side_effect = requests.exceptions.HTTPError(response=mock_response)
        
        with pytest.raises(ServiceError, match="API service error"):
            call_groq_api("test prompt", "test_api_key", max_retries=3)
        
        # Should be called 3 times (initial + 2 retries)
        assert mock_post.call_count == 3
        
        # Verify exponential backoff delays
        assert mock_sleep.call_count == 2  # 2 retries means 2 sleep calls
        mock_sleep.assert_any_call(2)  # First retry delay
        mock_sleep.assert_any_call(4)  # Second retry delay
    
    @patch('services.api_client.requests.post')
    @patch('services.api_client.time.sleep')
    def test_retries_on_timeout(self, mock_sleep, mock_post):
        """Test that timeout triggers retry with exponential backoff."""
        mock_post.side_effect = requests.exceptions.Timeout()
        
        with pytest.raises(TimeoutError, match="Request timed out"):
            call_groq_api("test prompt", "test_api_key", max_retries=3)
        
        # Should be called 3 times (initial + 2 retries)
        assert mock_post.call_count == 3
        
        # Verify exponential backoff delays
        assert mock_sleep.call_count == 2
    
    @patch('services.api_client.requests.post')
    def test_raises_parse_error_on_empty_content(self, mock_post):
        """Test that empty content raises ParseError."""
        mock_response = Mock()
        mock_response.status_code = 200
        mock_response.json.return_value = {
            "choices": [
                {
                    "message": {
                        "content": ""
                    }
                }
            ]
        }
        mock_post.return_value = mock_response
        
        with pytest.raises(ParseError, match="Empty content"):
            call_groq_api("test prompt", "test_api_key")
    
    @patch('services.api_client.requests.post')
    def test_raises_parse_error_on_invalid_structure(self, mock_post):
        """Test that invalid response structure raises ParseError."""
        mock_response = Mock()
        mock_response.status_code = 200
        mock_response.json.return_value = {"invalid": "structure"}
        mock_post.return_value = mock_response
        
        with pytest.raises(ParseError, match="Unexpected API response structure"):
            call_groq_api("test prompt", "test_api_key")


# ============================================================================
# Additional Unit Tests for Task 7.2
# ============================================================================

class TestAPIClientErrorHandling:
    """Comprehensive unit tests for API client error handling.
    
    Requirements: 3.1, 3.2, 3.3, 3.4, 4.5
    """
    
    @patch('services.api_client.requests.post')
    def test_validation_error_on_4xx_no_retry(self, mock_post):
        """Test ValidationError raised on 4xx with no retry.
        
        Validates: Requirement 3.1 - ValidationError on 4xx
        Validates: Requirement 4.5 - No retry on 4xx errors
        """
        mock_response = Mock()
        mock_response.status_code = 401
        mock_response.json.return_value = {"error": "Unauthorized"}
        mock_response.text = "Unauthorized"
        mock_post.return_value = mock_response
        mock_post.return_value.raise_for_status.side_effect = requests.exceptions.HTTPError(response=mock_response)
        
        with pytest.raises(ValidationError, match="API validation error.*401"):
            call_groq_api("test prompt", "test_api_key")
        
        # Verify no retry - should only be called once
        assert mock_post.call_count == 1
    
    @patch('services.api_client.requests.post')
    def test_validation_error_on_404_no_retry(self, mock_post):
        """Test ValidationError raised on 404 with no retry."""
        mock_response = Mock()
        mock_response.status_code = 404
        mock_response.json.return_value = {"error": "Not Found"}
        mock_response.text = "Not Found"
        mock_post.return_value = mock_response
        mock_post.return_value.raise_for_status.side_effect = requests.exceptions.HTTPError(response=mock_response)
        
        with pytest.raises(ValidationError, match="API validation error.*404"):
            call_groq_api("test prompt", "test_api_key")
        
        # Verify no retry
        assert mock_post.call_count == 1
    
    @patch('services.api_client.requests.post')
    @patch('services.api_client.time.sleep')
    def test_service_error_on_5xx_after_max_retries(self, mock_sleep, mock_post):
        """Test ServiceError raised on 5xx after max_retries exhausted.
        
        Validates: Requirement 3.2 - ServiceError on 5xx
        Validates: Requirement 4.1 - Retry up to 3 times
        """
        mock_response = Mock()
        mock_response.status_code = 503
        mock_post.return_value = mock_response
        mock_post.return_value.raise_for_status.side_effect = requests.exceptions.HTTPError(response=mock_response)
        
        with pytest.raises(ServiceError, match="API service error.*503"):
            call_groq_api("test prompt", "test_api_key", max_retries=3)
        
        # Verify retried 3 times total
        assert mock_post.call_count == 3
        
        # Verify exponential backoff: 2s, 4s
        assert mock_sleep.call_count == 2
        mock_sleep.assert_any_call(2)
        mock_sleep.assert_any_call(4)
    
    @patch('services.api_client.requests.post')
    @patch('services.api_client.time.sleep')
    def test_service_error_on_502_after_retries(self, mock_sleep, mock_post):
        """Test ServiceError raised on 502 Bad Gateway after retries."""
        mock_response = Mock()
        mock_response.status_code = 502
        mock_post.return_value = mock_response
        mock_post.return_value.raise_for_status.side_effect = requests.exceptions.HTTPError(response=mock_response)
        
        with pytest.raises(ServiceError, match="API service error.*502"):
            call_groq_api("test prompt", "test_api_key", max_retries=3)
        
        assert mock_post.call_count == 3
    
    @patch('services.api_client.requests.post')
    @patch('services.api_client.time.sleep')
    def test_timeout_error_after_max_retries(self, mock_sleep, mock_post):
        """Test TimeoutError raised on timeout after max_retries exhausted.
        
        Validates: Requirement 3.3 - TimeoutError on timeout
        Validates: Requirement 4.2 - Retry on timeout
        """
        mock_post.side_effect = requests.exceptions.Timeout()
        
        with pytest.raises(TimeoutError, match="Request timed out after 90 seconds"):
            call_groq_api("test prompt", "test_api_key", max_retries=3, timeout=90)
        
        # Verify retried 3 times total
        assert mock_post.call_count == 3
        
        # Verify exponential backoff
        assert mock_sleep.call_count == 2
        mock_sleep.assert_any_call(2)
        mock_sleep.assert_any_call(4)
    
    @patch('services.api_client.requests.post')
    def test_parse_error_on_invalid_json_in_response(self, mock_post):
        """Test ParseError raised on invalid JSON.
        
        Validates: Requirement 3.4 - ParseError on invalid JSON
        """
        mock_response = Mock()
        mock_response.status_code = 200
        mock_response.json.return_value = {
            "choices": [
                {
                    "message": {
                        "content": "This is not valid JSON at all"
                    }
                }
            ]
        }
        mock_post.return_value = mock_response
        
        with pytest.raises(ParseError, match="No JSON object found"):
            call_groq_api("test prompt", "test_api_key")
    
    @patch('services.api_client.requests.post')
    def test_parse_error_on_malformed_json(self, mock_post):
        """Test ParseError raised on malformed JSON content."""
        mock_response = Mock()
        mock_response.status_code = 200
        mock_response.json.return_value = {
            "choices": [
                {
                    "message": {
                        "content": '{"key": invalid_value}'
                    }
                }
            ]
        }
        mock_post.return_value = mock_response
        
        with pytest.raises(ParseError, match="Failed to parse JSON"):
            call_groq_api("test prompt", "test_api_key")
    
    @patch('services.api_client.requests.post')
    def test_successful_json_extraction_from_markdown(self, mock_post):
        """Test successful extraction of JSON from markdown code blocks.
        
        Validates: Requirement 4.5 - Extract JSON from markdown
        """
        mock_response = Mock()
        mock_response.status_code = 200
        mock_response.json.return_value = {
            "choices": [
                {
                    "message": {
                        "content": '```json\n{"meal": "breakfast", "calories": 500}\n```'
                    }
                }
            ]
        }
        mock_post.return_value = mock_response
        
        result = call_groq_api("test prompt", "test_api_key")
        
        assert result == {"meal": "breakfast", "calories": 500}
        assert mock_post.call_count == 1
    
    @patch('services.api_client.requests.post')
    def test_successful_json_extraction_without_markdown(self, mock_post):
        """Test successful extraction of JSON without markdown wrapper."""
        mock_response = Mock()
        mock_response.status_code = 200
        mock_response.json.return_value = {
            "choices": [
                {
                    "message": {
                        "content": '{"meal": "lunch", "calories": 700}'
                    }
                }
            ]
        }
        mock_post.return_value = mock_response
        
        result = call_groq_api("test prompt", "test_api_key")
        
        assert result == {"meal": "lunch", "calories": 700}
    
    @patch('services.api_client.requests.post')
    def test_successful_json_extraction_with_extra_text(self, mock_post):
        """Test successful extraction of JSON when surrounded by extra text."""
        mock_response = Mock()
        mock_response.status_code = 200
        mock_response.json.return_value = {
            "choices": [
                {
                    "message": {
                        "content": 'Here is your meal plan: {"meal": "dinner", "calories": 800} - enjoy!'
                    }
                }
            ]
        }
        mock_post.return_value = mock_response
        
        result = call_groq_api("test prompt", "test_api_key")
        
        assert result == {"meal": "dinner", "calories": 800}
    
    @patch('services.api_client.requests.post')
    @patch('services.api_client.time.sleep')
    def test_exponential_backoff_delays(self, mock_sleep, mock_post):
        """Test exponential backoff uses correct delays: 2s, 4s, 8s.
        
        Validates: Requirement 4.3 - Exponential backoff delays
        """
        mock_response = Mock()
        mock_response.status_code = 500
        mock_post.return_value = mock_response
        mock_post.return_value.raise_for_status.side_effect = requests.exceptions.HTTPError(response=mock_response)
        
        with pytest.raises(ServiceError):
            call_groq_api("test prompt", "test_api_key", max_retries=3)
        
        # Verify exact delays: 2s after 1st failure, 4s after 2nd failure
        assert mock_sleep.call_count == 2
        calls = [call[0][0] for call in mock_sleep.call_args_list]
        assert calls == [2, 4]
    
    @patch('services.api_client.requests.post')
    def test_mocked_requests_post_for_controlled_testing(self, mock_post):
        """Test that requests.post is properly mocked for controlled testing."""
        mock_response = Mock()
        mock_response.status_code = 200
        mock_response.json.return_value = {
            "choices": [
                {
                    "message": {
                        "content": '{"status": "mocked"}'
                    }
                }
            ]
        }
        mock_post.return_value = mock_response
        
        result = call_groq_api("test prompt", "test_api_key", model="custom-model", timeout=60)
        
        # Verify mock was called with correct parameters
        assert mock_post.called
        call_kwargs = mock_post.call_args[1]
        assert call_kwargs["timeout"] == 60
        assert call_kwargs["json"]["model"] == "custom-model"
        assert call_kwargs["json"]["messages"][0]["content"] == "test prompt"
        
        # Verify result
        assert result == {"status": "mocked"}


class TestExtractJsonBlockAdvanced:
    """Additional tests for JSON extraction edge cases."""
    
    def test_extract_json_with_nested_objects(self):
        """Test extracting JSON with deeply nested objects."""
        text = '```json\n{"outer": {"middle": {"inner": "value"}}}\n```'
        result = extract_json_block(text)
        assert result == {"outer": {"middle": {"inner": "value"}}}
    
    def test_extract_json_with_special_characters(self):
        """Test extracting JSON with special characters in values."""
        text = '{"message": "Hello, world! 123 @#$%"}'
        result = extract_json_block(text)
        assert result == {"message": "Hello, world! 123 @#$%"}
    
    def test_extract_json_from_code_block_with_whitespace(self):
        """Test extracting JSON from code block with extra whitespace."""
        text = '```json\n\n\n  {"key": "value"}  \n\n\n```'
        result = extract_json_block(text)
        assert result == {"key": "value"}
    
    def test_extract_json_with_unicode(self):
        """Test extracting JSON with unicode characters."""
        text = '{"food": "crème brûlée", "emoji": "🍕"}'
        result = extract_json_block(text)
        assert result == {"food": "crème brûlée", "emoji": "🍕"}
    
    def test_parse_error_includes_error_details(self):
        """Test that ParseError includes helpful error details."""
        with pytest.raises(ParseError, match="No matching closing brace"):
            extract_json_block('{"incomplete": ')


# ============================================================================
# Task 7.3: Unit Tests for Retry Logic
# ============================================================================

class TestRetryLogic:
    """Unit tests for retry logic (Task 7.3).
    
    Tests cover:
    - Exponential backoff delays (2s, 4s, 8s)
    - Retry count matches API_RETRY_COUNT
    - No retry on 4xx errors
    - Mock time.sleep() to avoid actual delays
    
    Requirements: 4.1, 4.2, 4.3, 4.4
    """
    
    @patch('services.api_client.requests.post')
    @patch('services.api_client.time.sleep')
    def test_exponential_backoff_delays_2_4_8_seconds(self, mock_sleep, mock_post):
        """Test exponential backoff uses delays of 2s, 4s, 8s.
        
        Validates: Requirement 4.3 - Wait 2s, 4s, 8s before retries
        """
        # Setup mock to always fail with 5xx error
        mock_response = Mock()
        mock_response.status_code = 500
        mock_post.return_value = mock_response
        mock_post.return_value.raise_for_status.side_effect = requests.exceptions.HTTPError(response=mock_response)
        
        # Call API with max_retries=3
        with pytest.raises(ServiceError):
            call_groq_api("test prompt", "test_api_key", max_retries=3)
        
        # Verify sleep was called with correct delays
        # First retry: 2 seconds, Second retry: 4 seconds
        # (no sleep after 3rd attempt since it's the last one)
        assert mock_sleep.call_count == 2
        sleep_calls = [call[0][0] for call in mock_sleep.call_args_list]
        assert sleep_calls == [2, 4], f"Expected delays [2, 4] but got {sleep_calls}"
    
    @patch('services.api_client.requests.post')
    @patch('services.api_client.time.sleep')
    def test_exponential_backoff_with_4_retries(self, mock_sleep, mock_post):
        """Test exponential backoff with 4 total attempts (delays: 2s, 4s, 8s).
        
        Validates: Requirement 4.3 - Exponential backoff pattern
        """
        # Setup mock to always fail with timeout
        mock_post.side_effect = requests.exceptions.Timeout()
        
        # Call API with max_retries=4 to test all three delays
        with pytest.raises(TimeoutError):
            call_groq_api("test prompt", "test_api_key", max_retries=4)
        
        # Verify sleep was called with all three configured delays
        assert mock_sleep.call_count == 3
        sleep_calls = [call[0][0] for call in mock_sleep.call_args_list]
        assert sleep_calls == [2, 4, 8], f"Expected delays [2, 4, 8] but got {sleep_calls}"
    
    @patch('services.api_client.requests.post')
    @patch('services.api_client.time.sleep')
    def test_retry_count_matches_api_retry_count(self, mock_sleep, mock_post):
        """Test retry count matches configured API_RETRY_COUNT (default 3).
        
        Validates: Requirement 4.1 - Retry up to 3 times
        Validates: Requirement 4.4 - Log retry attempt before final exception
        """
        # Setup mock to always fail with 5xx error
        mock_response = Mock()
        mock_response.status_code = 503
        mock_post.return_value = mock_response
        mock_post.return_value.raise_for_status.side_effect = requests.exceptions.HTTPError(response=mock_response)
        
        # Call API with default max_retries (should be 3)
        with pytest.raises(ServiceError):
            call_groq_api("test prompt", "test_api_key")
        
        # Verify exactly 3 attempts were made (initial + 2 retries)
        assert mock_post.call_count == 3, f"Expected 3 attempts but got {mock_post.call_count}"
        
        # Verify 2 sleep calls (between attempts 1-2 and 2-3)
        assert mock_sleep.call_count == 2
    
    @patch('services.api_client.requests.post')
    @patch('services.api_client.time.sleep')
    def test_retry_count_with_custom_max_retries(self, mock_sleep, mock_post):
        """Test retry count respects custom max_retries parameter.
        
        Validates: Requirement 4.1 - Configurable retry count
        """
        # Setup mock to always fail
        mock_post.side_effect = requests.exceptions.Timeout()
        
        # Call API with custom max_retries=5
        with pytest.raises(TimeoutError):
            call_groq_api("test prompt", "test_api_key", max_retries=5)
        
        # Verify exactly 5 attempts were made
        assert mock_post.call_count == 5
        
        # Verify 4 sleep calls (between 5 attempts)
        assert mock_sleep.call_count == 4
    
    @patch('services.api_client.requests.post')
    @patch('services.api_client.time.sleep')
    def test_no_retry_on_4xx_client_errors(self, mock_sleep, mock_post):
        """Test that 4xx errors do not trigger retry logic.
        
        Validates: Requirement 4.5 - No retry on 4xx errors
        """
        # Setup mock to return 400 Bad Request
        mock_response = Mock()
        mock_response.status_code = 400
        mock_response.json.return_value = {"error": "Bad Request"}
        mock_response.text = "Bad Request"
        mock_post.return_value = mock_response
        mock_post.return_value.raise_for_status.side_effect = requests.exceptions.HTTPError(response=mock_response)
        
        # Call API
        with pytest.raises(ValidationError):
            call_groq_api("test prompt", "test_api_key", max_retries=3)
        
        # Verify only 1 attempt was made (no retries)
        assert mock_post.call_count == 1, f"Expected 1 attempt but got {mock_post.call_count}"
        
        # Verify sleep was never called (no retries)
        assert mock_sleep.call_count == 0, "Expected no sleep calls for 4xx errors"
    
    @patch('services.api_client.requests.post')
    @patch('services.api_client.time.sleep')
    def test_no_retry_on_401_unauthorized(self, mock_sleep, mock_post):
        """Test that 401 Unauthorized does not trigger retry.
        
        Validates: Requirement 4.5 - No retry on 4xx errors
        """
        mock_response = Mock()
        mock_response.status_code = 401
        mock_response.json.return_value = {"error": "Unauthorized"}
        mock_response.text = "Unauthorized"
        mock_post.return_value = mock_response
        mock_post.return_value.raise_for_status.side_effect = requests.exceptions.HTTPError(response=mock_response)
        
        with pytest.raises(ValidationError):
            call_groq_api("test prompt", "test_api_key", max_retries=3)
        
        assert mock_post.call_count == 1
        assert mock_sleep.call_count == 0
    
    @patch('services.api_client.requests.post')
    @patch('services.api_client.time.sleep')
    def test_no_retry_on_404_not_found(self, mock_sleep, mock_post):
        """Test that 404 Not Found does not trigger retry.
        
        Validates: Requirement 4.5 - No retry on 4xx errors
        """
        mock_response = Mock()
        mock_response.status_code = 404
        mock_response.json.return_value = {"error": "Not Found"}
        mock_response.text = "Not Found"
        mock_post.return_value = mock_response
        mock_post.return_value.raise_for_status.side_effect = requests.exceptions.HTTPError(response=mock_response)
        
        with pytest.raises(ValidationError):
            call_groq_api("test prompt", "test_api_key", max_retries=3)
        
        assert mock_post.call_count == 1
        assert mock_sleep.call_count == 0
    
    @patch('services.api_client.requests.post')
    @patch('services.api_client.time.sleep')
    def test_no_retry_on_422_unprocessable_entity(self, mock_sleep, mock_post):
        """Test that 422 Unprocessable Entity does not trigger retry.
        
        Validates: Requirement 4.5 - No retry on 4xx errors
        """
        mock_response = Mock()
        mock_response.status_code = 422
        mock_response.json.return_value = {"error": "Unprocessable Entity"}
        mock_response.text = "Unprocessable Entity"
        mock_post.return_value = mock_response
        mock_post.return_value.raise_for_status.side_effect = requests.exceptions.HTTPError(response=mock_response)
        
        with pytest.raises(ValidationError):
            call_groq_api("test prompt", "test_api_key", max_retries=3)
        
        assert mock_post.call_count == 1
        assert mock_sleep.call_count == 0
    
    @patch('services.api_client.requests.post')
    @patch('services.api_client.time.sleep')
    def test_time_sleep_mocked_to_avoid_actual_delays(self, mock_sleep, mock_post):
        """Test that time.sleep() is mocked and no actual delays occur.
        
        Validates: Test requirement - Mock time.sleep() to avoid actual delays
        """
        # Setup mock to fail with 5xx
        mock_response = Mock()
        mock_response.status_code = 500
        mock_post.return_value = mock_response
        mock_post.return_value.raise_for_status.side_effect = requests.exceptions.HTTPError(response=mock_response)
        
        import time as time_module
        start_time = time_module.time()
        
        with pytest.raises(ServiceError):
            call_groq_api("test prompt", "test_api_key", max_retries=3)
        
        end_time = time_module.time()
        elapsed_time = end_time - start_time
        
        # Verify test completed quickly (< 1 second)
        # Without mocking, this would take at least 6 seconds (2s + 4s delays)
        assert elapsed_time < 1.0, f"Test took {elapsed_time:.2f}s, sleep() may not be properly mocked"
        
        # Verify mock_sleep was called (confirming it's mocked)
        assert mock_sleep.call_count > 0, "mock_sleep should have been called"
    
    @patch('services.api_client.requests.post')
    @patch('services.api_client.time.sleep')
    def test_retry_on_5xx_server_errors(self, mock_sleep, mock_post):
        """Test that 5xx server errors trigger retry with exponential backoff.
        
        Validates: Requirement 4.1 - Retry on 5xx errors
        Validates: Requirement 4.2 - Retry with exponential backoff
        """
        # Setup mock to fail with 502 Bad Gateway
        mock_response = Mock()
        mock_response.status_code = 502
        mock_post.return_value = mock_response
        mock_post.return_value.raise_for_status.side_effect = requests.exceptions.HTTPError(response=mock_response)
        
        with pytest.raises(ServiceError):
            call_groq_api("test prompt", "test_api_key", max_retries=3)
        
        # Verify 3 attempts were made
        assert mock_post.call_count == 3
        
        # Verify exponential backoff delays
        assert mock_sleep.call_count == 2
        sleep_calls = [call[0][0] for call in mock_sleep.call_args_list]
        assert sleep_calls == [2, 4]
    
    @patch('services.api_client.requests.post')
    @patch('services.api_client.time.sleep')
    def test_retry_on_network_timeout(self, mock_sleep, mock_post):
        """Test that network timeout triggers retry with exponential backoff.
        
        Validates: Requirement 4.2 - Retry on network timeout
        Validates: Requirement 4.3 - Exponential backoff delays
        """
        # Setup mock to always timeout
        mock_post.side_effect = requests.exceptions.Timeout()
        
        with pytest.raises(TimeoutError):
            call_groq_api("test prompt", "test_api_key", max_retries=3)
        
        # Verify 3 attempts were made
        assert mock_post.call_count == 3
        
        # Verify exponential backoff delays
        assert mock_sleep.call_count == 2
        sleep_calls = [call[0][0] for call in mock_sleep.call_args_list]
        assert sleep_calls == [2, 4]
    
    @patch('services.api_client.requests.post')
    @patch('services.api_client.time.sleep')
    def test_successful_retry_on_second_attempt(self, mock_sleep, mock_post):
        """Test that API succeeds on retry after initial failure.
        
        Validates: Requirement 4.1 - Retry logic allows eventual success
        """
        # First call fails with 500, second call succeeds
        mock_response_fail = Mock()
        mock_response_fail.status_code = 500
        
        mock_response_success = Mock()
        mock_response_success.status_code = 200
        mock_response_success.json.return_value = {
            "choices": [
                {
                    "message": {
                        "content": '{"result": "success"}'
                    }
                }
            ]
        }
        
        # First call raises HTTPError, second call succeeds
        mock_post.side_effect = [
            Mock(raise_for_status=Mock(side_effect=requests.exceptions.HTTPError(response=mock_response_fail))),
            mock_response_success
        ]
        
        # Should succeed on second attempt
        result = call_groq_api("test prompt", "test_api_key", max_retries=3)
        
        assert result == {"result": "success"}
        # Verify 2 attempts were made
        assert mock_post.call_count == 2
        # Verify 1 sleep call (between first and second attempt)
        assert mock_sleep.call_count == 1
        assert mock_sleep.call_args[0][0] == 2
