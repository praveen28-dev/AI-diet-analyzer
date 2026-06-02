"""
Unit tests for config module.

Tests the configuration loading and .gitignore enforcement functionality.
"""

import os
import tempfile
import shutil
from pathlib import Path

import pytest

# Import the config module functions
import sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from config import load_api_key, ensure_gitignore


class TestLoadApiKey:
    """Tests for load_api_key function."""
    
    def test_load_api_key_exists(self):
        """Test loading API key when it exists in environment."""
        # Set environment variable
        os.environ["GROQ_API_KEY"] = "test_key_123"
        
        result = load_api_key()
        
        assert result == "test_key_123"
        
        # Clean up
        del os.environ["GROQ_API_KEY"]
    
    def test_load_api_key_missing(self):
        """Test loading API key when it doesn't exist returns empty string."""
        # Ensure the key is not set
        if "GROQ_API_KEY" in os.environ:
            del os.environ["GROQ_API_KEY"]
        
        result = load_api_key()
        
        assert result == ""


class TestEnsureGitignore:
    """Tests for ensure_gitignore function."""
    
    def setup_method(self):
        """Create a temporary directory for each test."""
        self.test_dir = tempfile.mkdtemp()
        self.original_cwd = os.getcwd()
        os.chdir(self.test_dir)
    
    def teardown_method(self):
        """Clean up temporary directory after each test."""
        os.chdir(self.original_cwd)
        shutil.rmtree(self.test_dir)
    
    def test_ensure_gitignore_creates_file_if_missing(self):
        """Test that .gitignore is created with .env if it doesn't exist."""
        # Ensure .gitignore doesn't exist
        gitignore_path = Path(".gitignore")
        if gitignore_path.exists():
            gitignore_path.unlink()
        
        result = ensure_gitignore()
        
        assert result is True
        assert gitignore_path.exists()
        
        content = gitignore_path.read_text(encoding="utf-8")
        assert ".env" in content
    
    def test_ensure_gitignore_env_already_present(self):
        """Test that function returns True when .env is already in .gitignore."""
        # Create .gitignore with .env already present
        gitignore_path = Path(".gitignore")
        gitignore_path.write_text(".env\n__pycache__/\n*.pyc\n", encoding="utf-8")
        
        result = ensure_gitignore()
        
        assert result is True
        
        # Verify .env is still present and file wasn't modified unnecessarily
        content = gitignore_path.read_text(encoding="utf-8")
        assert ".env" in content
        assert content.count(".env") == 1  # Should not be duplicated
    
    def test_ensure_gitignore_adds_env_to_existing_file(self):
        """Test that .env is added to existing .gitignore if missing."""
        # Create .gitignore without .env
        gitignore_path = Path(".gitignore")
        gitignore_path.write_text("__pycache__/\n*.pyc\n", encoding="utf-8")
        
        result = ensure_gitignore()
        
        assert result is True
        
        content = gitignore_path.read_text(encoding="utf-8")
        assert ".env" in content
        assert "__pycache__/" in content  # Original content preserved
        assert "*.pyc" in content  # Original content preserved
    
    def test_ensure_gitignore_adds_env_to_file_without_trailing_newline(self):
        """Test that .env is added correctly when file doesn't end with newline."""
        # Create .gitignore without trailing newline
        gitignore_path = Path(".gitignore")
        gitignore_path.write_text("__pycache__/", encoding="utf-8")
        
        result = ensure_gitignore()
        
        assert result is True
        
        content = gitignore_path.read_text(encoding="utf-8")
        assert ".env" in content
        # Verify proper formatting (no double newlines or missing newlines)
        lines = content.split("\n")
        assert len([line for line in lines if line.strip()]) >= 2  # At least 2 non-empty lines
    
    def test_ensure_gitignore_recognizes_env_pattern(self):
        """Test that function recognizes .env even with whitespace."""
        # Create .gitignore with .env and whitespace
        gitignore_path = Path(".gitignore")
        gitignore_path.write_text("  .env  \n__pycache__/\n", encoding="utf-8")
        
        result = ensure_gitignore()
        
        assert result is True
        
        content = gitignore_path.read_text(encoding="utf-8")
        # Should not add duplicate
        assert content.count(".env") == 1


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
