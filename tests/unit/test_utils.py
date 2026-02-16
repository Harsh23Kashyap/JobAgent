"""
Unit Tests for Utilities

This module contains comprehensive unit tests for utility functions,
helper classes, and support modules.
"""

import pytest
import tempfile
import json
from pathlib import Path
from unittest.mock import Mock, MagicMock, patch
from typing import Dict, List, Any

from src.utils.validators import (
    EmailValidator, SkillValidator, ExperienceValidator,
    SalaryValidator, LocationValidator, validate_resume_data,
    validate_job_data, ValidationError
)
from src.utils.text_processing import (
    TextProcessor, normalize_text, extract_skills_from_text,
    calculate_text_similarity, clean_location_string
)
from src.utils.file_handler import (
    FileHandler, read_json_file, write_json_file,
    ensure_directory_exists, get_file_extension
)
from tests.conftest import AsyncTestCase


class TestEmailValidator:
    """Test cases for EmailValidator class."""

    def test_initialization(self):
        """Test EmailValidator initialization."""
        validator = EmailValidator()
        assert validator is not None

    def test_valid_email_addresses(self):
        """Test validation of valid email addresses."""
        validator = EmailValidator()

        valid_emails = [
            "test@example.com",
            "user.name@company.org",
            "firstname+lastname@domain.co.uk",
            "123@domain.com",
            "user_name@company-name.com"
        ]

        for email in valid_emails:
            assert validator.is_valid(email) is True, f"Email should be valid: {email}"

    def test_invalid_email_addresses(self):
        """Test validation of invalid email addresses."""
        validator = EmailValidator()

        invalid_emails = [
            "invalid-email",
            "@domain.com",
            "user@",
            "user name@domain.com",  # Space in local part
            "user@domain",  # Missing TLD
            "",  # Empty string
            "user@.com",  # Missing domain
            "user..name@domain.com"  # Consecutive dots
        ]

        for email in invalid_emails:
            assert validator.is_valid(email) is False, f"Email should be invalid: {email}"

    def test_email_normalization(self):
        """Test email address normalization."""
        validator = EmailValidator()

        test_cases = [
            ("Test@Example.COM", "test@example.com"),
            ("  user@domain.org  ", "user@domain.org"),
            ("User.Name@Company.Co.UK", "user.name@company.co.uk")
        ]

        for input_email, expected in test_cases:
            normalized = validator.normalize(input_email)
            assert normalized == expected, f"Expected {expected}, got {normalized}"

    def test_email_domain_validation(self):
        """Test email domain validation."""
        validator = EmailValidator(check_domain=True)

        # This would require actual domain checking implementation
        # For now, test the structure
        email = "test@example.com"
        result = validator.is_valid(email)
        assert isinstance(result, bool)


class TestSkillValidator:
    """Test cases for SkillValidator class."""

    def test_initialization(self):
        """Test SkillValidator initialization."""
        validator = SkillValidator()
        assert validator is not None

    def test_valid_skills(self):
        """Test validation of valid skills."""
        validator = SkillValidator()

        valid_skills = [
            "Python",
            "JavaScript",
            "Machine Learning",
            "Data Analysis",
            "React.js",
            "C++",
            "Node.js"
        ]

        for skill in valid_skills:
            assert validator.is_valid_skill(skill) is True, f"Skill should be valid: {skill}"

    def test_invalid_skills(self):
        """Test validation of invalid skills."""
        validator = SkillValidator()

        invalid_skills = [
            "",  # Empty string
            "   ",  # Only whitespace
            "a",  # Too short
            "x" * 100,  # Too long
            "123",  # Only numbers
            "!@#$%"  # Only special characters
        ]

        for skill in invalid_skills:
            assert validator.is_valid_skill(skill) is False, f"Skill should be invalid: {skill}"

    def test_skill_normalization(self):
        """Test skill normalization."""
        validator = SkillValidator()

        test_cases = [
            ("python", "Python"),
            ("JAVASCRIPT", "JavaScript"),
            ("  react.js  ", "React.js"),
            ("machine-learning", "Machine Learning"),
            ("c++", "C++")
        ]

        for input_skill, expected in test_cases:
            normalized = validator.normalize_skill(input_skill)
            assert normalized == expected, f"Expected {expected}, got {normalized}"

    def test_skill_list_validation(self):
        """Test validation of skill lists."""
        validator = SkillValidator()

        # Valid skill list
        valid_skills = ["Python", "JavaScript", "React"]
        assert validator.validate_skill_list(valid_skills) is True

        # Invalid skill list (contains invalid skill)
        invalid_skills = ["Python", "", "React"]
        assert validator.validate_skill_list(invalid_skills) is False

        # Empty list
        assert validator.validate_skill_list([]) is False

        # Too many skills
        too_many_skills = [f"Skill_{i}" for i in range(100)]
        assert validator.validate_skill_list(too_many_skills) is False


class TestExperienceValidator:
    """Test cases for ExperienceValidator class."""

    def test_initialization(self):
        """Test ExperienceValidator initialization."""
        validator = ExperienceValidator()
        assert validator is not None

    def test_valid_experience_values(self):
        """Test validation of valid experience values."""
        validator = ExperienceValidator()

        valid_values = [0, 1, 5, 10, 20, 30, 40]

        for value in valid_values:
            assert validator.is_valid(value) is True, f"Experience should be valid: {value}"

    def test_invalid_experience_values(self):
        """Test validation of invalid experience values."""
        validator = ExperienceValidator()

        invalid_values = [-1, -5, 51, 100, None, "5", 3.5]

        for value in invalid_values:
            assert validator.is_valid(value) is False, f"Experience should be invalid: {value}"

    def test_experience_range_validation(self):
        """Test experience range validation."""
        validator = ExperienceValidator(min_experience=0, max_experience=40)

        assert validator.is_valid(0) is True
        assert validator.is_valid(40) is True
        assert validator.is_valid(-1) is False
        assert validator.is_valid(41) is False

    def test_experience_parsing(self):
        """Test experience value parsing from text."""
        validator = ExperienceValidator()

        test_cases = [
            ("5", 5),
            ("10 years", 10),
            ("3+ years", 3),
            ("5-7 years", 6),  # Average
            ("Fresh Graduate", 0),
            ("Entry Level", 0)
        ]

        for input_text, expected in test_cases:
            parsed = validator.parse_experience(input_text)
            assert parsed == expected, f"Expected {expected}, got {parsed}"


class TestSalaryValidator:
    """Test cases for SalaryValidator class."""

    def test_initialization(self):
        """Test SalaryValidator initialization."""
        validator = SalaryValidator()
        assert validator is not None

    def test_valid_salary_values(self):
        """Test validation of valid salary values."""
        validator = SalaryValidator()

        valid_values = [30000, 50000, 100000, 200000, 500000]

        for value in valid_values:
            assert validator.is_valid(value) is True, f"Salary should be valid: {value}"

    def test_invalid_salary_values(self):
        """Test validation of invalid salary values."""
        validator = SalaryValidator()

        invalid_values = [-1000, 0, 10000, 1000000, None, "50000", 50000.5]

        for value in invalid_values:
            assert validator.is_valid(value) is False, f"Salary should be invalid: {value}"

    def test_salary_range_validation(self):
        """Test salary range validation."""
        validator = SalaryValidator()

        # Valid range
        assert validator.validate_range(80000, 120000) is True

        # Invalid range (min > max)
        assert validator.validate_range(120000, 80000) is False

        # Invalid values
        assert validator.validate_range(-10000, 50000) is False
        assert validator.validate_range(80000, 1000000) is False

    def test_salary_parsing(self):
        """Test salary parsing from text."""
        validator = SalaryValidator()

        test_cases = [
            ("$80,000", 80000),
            ("100K", 100000),
            ("$120,000 - $150,000", (120000, 150000)),
            ("80k-100k", (80000, 100000)),
            ("Competitive", None)
        ]

        for input_text, expected in test_cases:
            parsed = validator.parse_salary(input_text)
            assert parsed == expected, f"Expected {expected}, got {parsed}"


class TestLocationValidator:
    """Test cases for LocationValidator class."""

    def test_initialization(self):
        """Test LocationValidator initialization."""
        validator = LocationValidator()
        assert validator is not None

    def test_valid_locations(self):
        """Test validation of valid locations."""
        validator = LocationValidator()

        valid_locations = [
            "San Francisco, CA",
            "New York, NY",
            "Remote",
            "London, UK",
            "Toronto, ON, Canada"
        ]

        for location in valid_locations:
            assert validator.is_valid(location) is True, f"Location should be valid: {location}"

    def test_invalid_locations(self):
        """Test validation of invalid locations."""
        validator = LocationValidator()

        invalid_locations = [
            "",  # Empty
            "   ",  # Whitespace only
            "a",  # Too short
            "x" * 200,  # Too long
            "123456",  # Only numbers
            "!@#$%"  # Only special characters
        ]

        for location in invalid_locations:
            assert validator.is_valid(location) is False, f"Location should be invalid: {location}"

    def test_location_normalization(self):
        """Test location normalization."""
        validator = LocationValidator()

        test_cases = [
            ("san francisco, ca", "San Francisco, CA"),
            ("  NEW YORK, NY  ", "New York, NY"),
            ("remote", "Remote"),
            ("london, united kingdom", "London, UK")
        ]

        for input_location, expected in test_cases:
            normalized = validator.normalize(input_location)
            assert normalized == expected, f"Expected {expected}, got {normalized}"

    def test_location_parsing(self):
        """Test location parsing and components extraction."""
        validator = LocationValidator()

        test_cases = [
            ("San Francisco, CA", {"city": "San Francisco", "state": "CA", "country": "US"}),
            ("Remote", {"city": None, "state": None, "country": None, "remote": True}),
            ("London, UK", {"city": "London", "state": None, "country": "UK"})
        ]

        for location, expected in test_cases:
            parsed = validator.parse_location(location)
            for key, value in expected.items():
                assert parsed.get(key) == value, f"Expected {key}={value}, got {parsed.get(key)}"


class TestTextProcessor:
    """Test cases for TextProcessor class."""

    def test_initialization(self):
        """Test TextProcessor initialization."""
        processor = TextProcessor()
        assert processor is not None

    def test_text_normalization(self):
        """Test text normalization."""
        processor = TextProcessor()

        test_cases = [
            ("Hello World", "hello world"),
            ("  PYTHON  ", "python"),
            ("JavaScript/Node.js", "javascript node js"),
            ("C++ Programming", "c programming"),
            ("React.js & Vue.js", "react js vue js")
        ]

        for input_text, expected in test_cases:
            normalized = processor.normalize_text(input_text)
            assert normalized == expected, f"Expected {expected}, got {normalized}"

    def test_skill_extraction(self):
        """Test skill extraction from text."""
        processor = TextProcessor()

        text = """
        I have 5 years of experience in Python programming and JavaScript development.
        I'm proficient in React, Node.js, and have worked with PostgreSQL databases.
        Also experienced in Docker containerization and AWS cloud services.
        """

        skills = processor.extract_skills(text)

        expected_skills = ["Python", "JavaScript", "React", "Node.js", "PostgreSQL", "Docker", "AWS"]

        for skill in expected_skills:
            assert skill.lower() in [s.lower() for s in skills], f"Should extract skill: {skill}"

    def test_text_similarity_calculation(self):
        """Test text similarity calculation."""
        processor = TextProcessor()

        # Identical texts
        similarity1 = processor.calculate_similarity("Python programming", "Python programming")
        assert similarity1 == 1.0

        # Similar texts
        similarity2 = processor.calculate_similarity("Python developer", "Python programming")
        assert 0.3 <= similarity2 <= 0.8

        # Different texts
        similarity3 = processor.calculate_similarity("Python programming", "Cooking recipes")
        assert similarity3 < 0.3

    def test_text_cleaning(self):
        """Test text cleaning functionality."""
        processor = TextProcessor()

        dirty_text = """
        Hello!!!   This is a test...
        With multiple    spaces and
        special characters @#$%^&*()
        """

        cleaned = processor.clean_text(dirty_text)

        # Should remove extra spaces and special characters
        assert "!!!" not in cleaned
        assert "..." not in cleaned
        assert "@#$" not in cleaned
        assert "  " not in cleaned  # No double spaces

    def test_keyword_extraction(self):
        """Test keyword extraction from text."""
        processor = TextProcessor()

        text = """
        Looking for a Senior Software Engineer with strong background in
        Python, Django, and REST API development. Experience with
        PostgreSQL, Redis, and AWS is highly preferred.
        """

        keywords = processor.extract_keywords(text)

        expected_keywords = ["python", "django", "api", "postgresql", "redis", "aws"]

        for keyword in expected_keywords:
            assert any(keyword in kw.lower() for kw in keywords), f"Should extract keyword: {keyword}"


class TestFileHandler:
    """Test cases for FileHandler class."""

    def test_initialization(self):
        """Test FileHandler initialization."""
        handler = FileHandler()
        assert handler is not None

    def test_json_file_operations(self, temp_dir):
        """Test JSON file read/write operations."""
        handler = FileHandler()

        test_data = {
            "name": "John Doe",
            "skills": ["Python", "JavaScript"],
            "experience": 5
        }

        json_file = temp_dir / "test.json"

        # Write JSON file
        success = handler.write_json(str(json_file), test_data)
        assert success is True
        assert json_file.exists()

        # Read JSON file
        loaded_data = handler.read_json(str(json_file))
        assert loaded_data == test_data

    def test_json_file_read_error(self, temp_dir):
        """Test JSON file read error handling."""
        handler = FileHandler()

        # Try to read non-existent file
        result = handler.read_json(str(temp_dir / "nonexistent.json"))
        assert result is None

        # Try to read invalid JSON
        invalid_json_file = temp_dir / "invalid.json"
        invalid_json_file.write_text("{ invalid json }")

        result = handler.read_json(str(invalid_json_file))
        assert result is None

    def test_directory_operations(self, temp_dir):
        """Test directory operations."""
        handler = FileHandler()

        new_dir = temp_dir / "new_directory"

        # Create directory
        success = handler.ensure_directory(str(new_dir))
        assert success is True
        assert new_dir.exists()
        assert new_dir.is_dir()

        # Create nested directory
        nested_dir = temp_dir / "level1" / "level2" / "level3"
        success = handler.ensure_directory(str(nested_dir))
        assert success is True
        assert nested_dir.exists()

    def test_file_extension_detection(self):
        """Test file extension detection."""
        handler = FileHandler()

        test_cases = [
            ("test.json", ".json"),
            ("document.pdf", ".pdf"),
            ("image.PNG", ".png"),
            ("archive.tar.gz", ".gz"),
            ("no_extension", ""),
            (".hidden_file", "")
        ]

        for filename, expected in test_cases:
            ext = handler.get_file_extension(filename)
            assert ext == expected, f"Expected {expected}, got {ext}"

    def test_file_size_calculation(self, temp_dir):
        """Test file size calculation."""
        handler = FileHandler()

        test_file = temp_dir / "size_test.txt"
        test_content = "A" * 1000  # 1000 characters
        test_file.write_text(test_content)

        size = handler.get_file_size(str(test_file))
        assert size == 1000

        # Test non-existent file
        size = handler.get_file_size(str(temp_dir / "nonexistent.txt"))
        assert size == 0

    def test_backup_file_creation(self, temp_dir):
        """Test backup file creation."""
        handler = FileHandler()

        original_file = temp_dir / "original.json"
        test_data = {"test": "data"}

        # Create original file
        handler.write_json(str(original_file), test_data)

        # Create backup
        backup_created = handler.create_backup(str(original_file))
        assert backup_created is True

        # Check backup file exists
        backup_file = temp_dir / "original.json.backup"
        assert backup_file.exists()

        # Verify backup content
        backup_data = handler.read_json(str(backup_file))
        assert backup_data == test_data


class TestUtilityFunctions:
    """Test cases for standalone utility functions."""

    def test_normalize_text_function(self):
        """Test normalize_text standalone function."""
        test_cases = [
            ("Hello World", "hello world"),
            ("PYTHON", "python"),
            ("  JavaScript  ", "javascript"),
            ("React.js", "react js")
        ]

        for input_text, expected in test_cases:
            result = normalize_text(input_text)
            assert result == expected

    def test_extract_skills_from_text_function(self):
        """Test extract_skills_from_text standalone function."""
        text = "I know Python, JavaScript, and React. Also experienced with Docker."

        skills = extract_skills_from_text(text)

        expected = ["Python", "JavaScript", "React", "Docker"]
        for skill in expected:
            assert skill in skills

    def test_calculate_text_similarity_function(self):
        """Test calculate_text_similarity standalone function."""
        # Test identical strings
        similarity = calculate_text_similarity("test", "test")
        assert similarity == 1.0

        # Test completely different strings
        similarity = calculate_text_similarity("python", "cooking")
        assert similarity < 0.5

        # Test similar strings
        similarity = calculate_text_similarity("python programming", "python developer")
        assert 0.3 <= similarity <= 0.8

    def test_clean_location_string_function(self):
        """Test clean_location_string standalone function."""
        test_cases = [
            ("san francisco, ca", "San Francisco, CA"),
            ("NEW YORK, NY", "New York, NY"),
            ("  remote  ", "Remote"),
            ("london, uk", "London, UK")
        ]

        for input_location, expected in test_cases:
            result = clean_location_string(input_location)
            assert result == expected

    def test_read_json_file_function(self, temp_dir):
        """Test read_json_file standalone function."""
        test_data = {"key": "value", "number": 42}
        json_file = temp_dir / "test.json"

        # Create test file
        with open(json_file, 'w') as f:
            json.dump(test_data, f)

        # Test reading
        loaded_data = read_json_file(str(json_file))
        assert loaded_data == test_data

        # Test non-existent file
        result = read_json_file(str(temp_dir / "nonexistent.json"))
        assert result is None

    def test_write_json_file_function(self, temp_dir):
        """Test write_json_file standalone function."""
        test_data = {"name": "test", "values": [1, 2, 3]}
        json_file = temp_dir / "output.json"

        # Test writing
        success = write_json_file(str(json_file), test_data)
        assert success is True
        assert json_file.exists()

        # Verify content
        with open(json_file, 'r') as f:
            loaded_data = json.load(f)
        assert loaded_data == test_data

    def test_ensure_directory_exists_function(self, temp_dir):
        """Test ensure_directory_exists standalone function."""
        new_dir = temp_dir / "new_folder"

        success = ensure_directory_exists(str(new_dir))
        assert success is True
        assert new_dir.exists()

        # Test existing directory
        success = ensure_directory_exists(str(new_dir))
        assert success is True

    def test_get_file_extension_function(self):
        """Test get_file_extension standalone function."""
        test_cases = [
            ("document.pdf", ".pdf"),
            ("image.jpg", ".jpg"),
            ("archive.tar.gz", ".gz"),
            ("no_extension", ""),
            (".hidden", "")
        ]

        for filename, expected in test_cases:
            result = get_file_extension(filename)
            assert result == expected


class TestValidationIntegration:
    """Integration tests for validation functions."""

    def test_validate_resume_data_success(self):
        """Test successful resume data validation."""
        valid_resume_data = {
            "resume_id": "test_001",
            "name": "John Doe",
            "email": "john@example.com",
            "skills": ["Python", "JavaScript", "React"],
            "years_experience": 5,
            "location": "San Francisco, CA",
            "salary_expectation_min": 100000,
            "salary_expectation_max": 120000
        }

        result = validate_resume_data(valid_resume_data)
        assert result["valid"] is True
        assert len(result["errors"]) == 0

    def test_validate_resume_data_errors(self):
        """Test resume data validation with errors."""
        invalid_resume_data = {
            "resume_id": "",  # Empty ID
            "name": "John Doe",
            "email": "invalid-email",  # Invalid email
            "skills": [],  # Empty skills
            "years_experience": -1,  # Invalid experience
            "location": "",  # Empty location
            "salary_expectation_min": 150000,  # Min > Max
            "salary_expectation_max": 100000
        }

        result = validate_resume_data(invalid_resume_data)
        assert result["valid"] is False
        assert len(result["errors"]) > 0

        # Check specific error types
        error_fields = [error["field"] for error in result["errors"]]
        assert "resume_id" in error_fields
        assert "email" in error_fields
        assert "skills" in error_fields
        assert "years_experience" in error_fields

    def test_validate_job_data_success(self):
        """Test successful job data validation."""
        valid_job_data = {
            "job_id": "job_001",
            "title": "Software Engineer",
            "company": "TechCorp",
            "required_skills": ["Python", "React"],
            "experience_required": 3,
            "location": "Remote",
            "salary_range_min": 90000,
            "salary_range_max": 130000
        }

        result = validate_job_data(valid_job_data)
        assert result["valid"] is True
        assert len(result["errors"]) == 0

    def test_validate_job_data_errors(self):
        """Test job data validation with errors."""
        invalid_job_data = {
            "job_id": "",  # Empty ID
            "title": "",  # Empty title
            "company": "TechCorp",
            "required_skills": [],  # Empty skills
            "experience_required": -1,  # Invalid experience
            "location": "",  # Empty location
            "salary_range_min": 150000,  # Min > Max
            "salary_range_max": 100000
        }

        result = validate_job_data(invalid_job_data)
        assert result["valid"] is False
        assert len(result["errors"]) > 0


# Performance tests
@pytest.mark.performance
class TestUtilsPerformance:
    """Performance tests for utility functions."""

    def test_text_processing_performance(self):
        """Test text processing performance."""
        import time

        processor = TextProcessor()

        # Large text processing
        large_text = " ".join(["Python programming"] * 1000)

        start_time = time.time()

        for _ in range(100):
            processor.normalize_text(large_text)

        end_time = time.time()
        total_time = end_time - start_time

        # Should process large text 100 times in less than 2 seconds
        assert total_time < 2.0, f"Text processing too slow: {total_time:.3f}s"

    def test_validation_performance(self):
        """Test validation performance."""
        import time

        start_time = time.time()

        # Validate many resume records
        for i in range(1000):
            resume_data = {
                "resume_id": f"resume_{i}",
                "name": f"User {i}",
                "email": f"user{i}@example.com",
                "skills": ["Python", "JavaScript"],
                "years_experience": i % 20,
                "location": "Remote"
            }
            validate_resume_data(resume_data)

        end_time = time.time()
        total_time = end_time - start_time

        # Should validate 1000 resumes in less than 2 seconds
        assert total_time < 2.0, f"Validation too slow: {total_time:.3f}s"