import os
import logging
import pytest
from unittest.mock import patch
from acs_msprobe.tools.log import get_log_level


# Mock constants for testing
class MockConstants:
    ADVISOR_LOG_LEVEL = "ADVISOR_LOG_LEVEL"
    DEFAULT_LOG_LEVEL = "INFO"


@pytest.fixture
def mock_constants():
    with patch('debug.accuracy_tools.msprobe.pytorch.nan_analyse.acs_msprobe.tools.log.const', MockConstants()):
        yield


def test_get_log_level_default(mock_constants):
    with patch.dict(os.environ, clear=True):
        assert get_log_level() == "INFO"


def test_get_log_level_valid_env(mock_constants):
    test_cases = [
        ("DEBUG", "DEBUG"),
        ("INFO", "INFO"),
        ("WARNING", "WARNING"),
        ("ERROR", "ERROR"),
        ("CRITICAL", "CRITICAL"),
    ]
    for env_value, expected in test_cases:
        with patch.dict(os.environ, {MockConstants.ADVISOR_LOG_LEVEL: env_value}):
            assert get_log_level() == expected


def test_get_log_level_invalid_env(mock_constants):
    with patch.dict(os.environ, {MockConstants.ADVISOR_LOG_LEVEL: "INVALID"}):
        with pytest.raises(AttributeError) as excinfo:
            get_log_level()
        assert "Invalid log level" in str(excinfo.value)


def test_get_log_level_case_insensitive(mock_constants):
    with patch.dict(os.environ, {MockConstants.ADVISOR_LOG_LEVEL: "debug"}):
        assert get_log_level() == "DEBUG"
