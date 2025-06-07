import os
import pytest
from unittest.mock import patch
from acs_msprobe.dataset.base_dataset import Dataset


class TestDataset:
    @pytest.fixture
    def mock_logger(self):
        with patch('acs_msprobe.dataset.base_dataset.logger') as mock:
            yield mock

    def test_init_with_valid_path(self, tmp_path, mock_logger):
        """Test initialization with valid file path"""
        test_file = tmp_path / "test.txt"
        test_file.write_text("test content")

        dataset = Dataset(str(test_file))
        assert dataset.input_path == os.path.abspath(str(test_file))
        assert isinstance(dataset.dataset, dict)
        mock_logger.debug.assert_called_once_with(
            "Init %s with input_path: %s", "Dataset", os.path.abspath(str(test_file))
        )

    def test_init_with_none_path(self):
        """Test initialization with None path"""
        with pytest.raises(FileNotFoundError) as excinfo:
            Dataset(None)
        assert "Dataset file None not found." in str(excinfo.value)

    def test_init_with_invalid_path(self):
        """Test initialization with non-existent path"""
        invalid_path = "/path/that/does/not/exist"
        with pytest.raises(FileNotFoundError) as excinfo:
            Dataset(invalid_path)
        assert f"Dataset file {invalid_path} not found." in str(excinfo.value)

    def test_len_method(self, tmp_path):
        """Test __len__ method"""
        test_file = tmp_path / "test.txt"
        test_file.write_text("test content")

        dataset = Dataset(str(test_file))
        assert len(dataset) == 0  # dataset is empty dict by default

        dataset.dataset = {"key1": "value1", "key2": "value2"}
        assert len(dataset) == 2

    def test_parse_method_not_implemented(self, tmp_path):
        """Test abstract parse method raises NotImplementedError"""
        test_file = tmp_path / "test.txt"
        test_file.write_text("test content")

        dataset = Dataset(str(test_file))
        with pytest.raises(NotImplementedError) as excinfo:
            dataset.parse()
        assert "parse method not implemented." in str(excinfo.value)