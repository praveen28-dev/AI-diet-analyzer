"""
API Client module for Groq API communication.

This module handles all Groq API interactions with comprehensive error handling,
retry logic with exponential backoff, and JSON extraction from various response formats.
"""

import json
import re
import time
import logging
import requests
from typing import Optional

from config import (
    GROQ_API_URL,
    DEFAULT_MODEL,
    API_TIMEOUT,
    API_RETRY_COUNT,
    API_RETRY_DELAYS,
)

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


# ============================================================================
# Custom Exceptions
# ============================================================================

class APIError(Exception):
    """Base exception for API-related errors."""
    pass


class ValidationError(APIError):
    """Raised when API returns 4xx validation error."""
    pass


class ServiceError(APIError):
    """Raised when API returns 5xx service error."""
    pass


class TimeoutError(APIError):
    """Raised when API request times out."""
    pass


class ParseError(APIError):
    """Raised when API response cannot be parsed."""
    pass


# ============================================================================
# JSON Extraction Functions
# ============================================================================

def extract_json_block(text: str) -> dict:
    """Extract JSON from text that may contain markdown code blocks.
    
    Args:
        text: Raw text potentially containing JSON
        
    Returns:
        Parsed JSON dictionary
        
    Raises:
        ParseError: If JSON cannot be extracted or parsed
        
    Implementation:
        - Try to match ```json ... ``` blocks first
        - Fall back to finding { ... } in text
        - Use json.loads() with proper error handling
    """
    if not text or not isinstance(text, str):
        raise ParseError("Invalid input: text must be a non-empty string")
    
    # Try to match ```json ... ``` blocks first
    json_block_pattern = r'```json\s*\n(.*?)\n```'
    match = re.search(json_block_pattern, text, re.DOTALL | re.IGNORECASE)
    
    if match:
        json_text = match.group(1).strip()
        try:
            return json.loads(json_text)
        except json.JSONDecodeError as e:
            raise ParseError(f"Failed to parse JSON from code block: {str(e)}")
    
    # Fall back to finding { ... } in text
    # Find the first { and the last matching }
    first_brace = text.find('{')
    if first_brace == -1:
        raise ParseError("No JSON object found in text")
    
    # Find matching closing brace (simple approach - count braces)
    brace_count = 0
    last_brace = -1
    for i in range(first_brace, len(text)):
        if text[i] == '{':
            brace_count += 1
        elif text[i] == '}':
            brace_count -= 1
            if brace_count == 0:
                last_brace = i
                break
    
    if last_brace == -1:
        raise ParseError("No matching closing brace found for JSON object")
    
    json_text = text[first_brace:last_brace + 1]
    
    try:
        return json.loads(json_text)
    except json.JSONDecodeError as e:
        raise ParseError(f"Failed to parse JSON: {str(e)}")


# ============================================================================
# API Client Functions
# ============================================================================

def call_groq_api(
    prompt: str,
    api_key: str,
    model: str = DEFAULT_MODEL,
    timeout: int = API_TIMEOUT,
    max_retries: int = API_RETRY_COUNT
) -> dict:
    """Call Groq API with retry logic for transient failures.
    
    Args:
        prompt: The prompt to send to the API
        api_key: Groq API key
        model: Model name to use
        timeout: Request timeout in seconds
        max_retries: Maximum number of retry attempts
        
    Returns:
        Parsed JSON response from the API
        
    Raises:
        ValidationError: On 4xx errors (no retry)
        ServiceError: On 5xx errors after all retries exhausted
        TimeoutError: On timeout after all retries exhausted
        ParseError: On JSON parsing errors
        
    Implementation:
        - Use requests.post with timeout parameter
        - Catch requests.HTTPError and check status code
        - Implement exponential backoff using API_RETRY_DELAYS
        - Log retry attempts
        - Only retry on 5xx errors and timeouts
        - Extract JSON from response with extract_json_block()
    """
    if not api_key:
        raise ValidationError("API key is required but was not provided")
    
    if not prompt:
        raise ValidationError("Prompt is required but was not provided")
    
    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json"
    }
    
    payload = {
        "model": model,
        "messages": [
            {
                "role": "user",
                "content": prompt
            }
        ]
    }
    
    last_exception: Optional[APIError] = None
    
    for attempt in range(max_retries):
        try:
            response = requests.post(
                GROQ_API_URL,
                headers=headers,
                json=payload,
                timeout=timeout
            )
            
            # Raise HTTPError for bad status codes
            response.raise_for_status()
            
            # Extract response content
            response_data = response.json()
            
            # Extract the actual content from the Groq API response structure
            if "choices" in response_data and len(response_data["choices"]) > 0:
                content = response_data["choices"][0].get("message", {}).get("content", "")
                if not content:
                    raise ParseError("Empty content in API response")
                
                # Extract JSON from the content
                return extract_json_block(content)
            else:
                raise ParseError("Unexpected API response structure")
        
        except requests.exceptions.Timeout as e:
            last_exception = TimeoutError(f"Request timed out after {timeout} seconds")
            logger.warning(f"Timeout on attempt {attempt + 1}/{max_retries}")
            
            # Retry with exponential backoff
            if attempt < max_retries - 1:
                delay = API_RETRY_DELAYS[attempt] if attempt < len(API_RETRY_DELAYS) else API_RETRY_DELAYS[-1]
                logger.info(f"Retrying in {delay} seconds...")
                time.sleep(delay)
            else:
                logger.error(f"All {max_retries} retry attempts exhausted due to timeout")
                raise last_exception
        
        except requests.exceptions.HTTPError as e:
            status_code = e.response.status_code
            
            # 4xx errors - validation errors, do not retry
            if 400 <= status_code < 500:
                error_message = f"API validation error (HTTP {status_code})"
                try:
                    error_detail = e.response.json()
                    error_message += f": {error_detail}"
                except (json.JSONDecodeError, ValueError):
                    error_message += f": {e.response.text}"
                raise ValidationError(error_message)
            
            # 5xx errors - service errors, retry
            elif 500 <= status_code < 600:
                last_exception = ServiceError(f"API service error (HTTP {status_code})")
                logger.warning(f"Service error on attempt {attempt + 1}/{max_retries}: HTTP {status_code}")
                
                # Retry with exponential backoff
                if attempt < max_retries - 1:
                    delay = API_RETRY_DELAYS[attempt] if attempt < len(API_RETRY_DELAYS) else API_RETRY_DELAYS[-1]
                    logger.info(f"Retrying in {delay} seconds...")
                    time.sleep(delay)
                else:
                    logger.error(f"All {max_retries} retry attempts exhausted due to service error")
                    raise last_exception
            
            else:
                # Other HTTP errors
                raise APIError(f"Unexpected HTTP error: {status_code}")
        
        except requests.exceptions.RequestException as e:
            # Other request exceptions (connection errors, etc.)
            last_exception = ServiceError(f"Request failed: {str(e)}")
            logger.warning(f"Request exception on attempt {attempt + 1}/{max_retries}: {str(e)}")
            
            # Retry with exponential backoff
            if attempt < max_retries - 1:
                delay = API_RETRY_DELAYS[attempt] if attempt < len(API_RETRY_DELAYS) else API_RETRY_DELAYS[-1]
                logger.info(f"Retrying in {delay} seconds...")
                time.sleep(delay)
            else:
                logger.error(f"All {max_retries} retry attempts exhausted due to request exception")
                raise last_exception
        
        except ParseError as e:
            # JSON parsing errors - don't retry
            logger.exception("Failed to parse API response")
            raise
        
        except Exception as e:
            # Unexpected errors
            logger.exception("Unexpected error during API call")
            raise APIError(f"Unexpected error during API call: {str(e)}")
    
    # Should not reach here, but just in case
    if last_exception:
        raise last_exception
    raise APIError("Failed to call API for unknown reason")
