import unittest
from unittest.mock import Mock
from acs_msprobe.analyzer.base_analyzer import Analyzer
from torch.utils.data import Dataset


class TestAnalyzer(unittest.TestCase):
    def setUp(self):
        # Create a mock Dataset for testing
        self.mock_dataset = Mock(spec=Dataset)

    def test_init_with_valid_dataset(self):
        """Test initialization with a valid Dataset instance"""
        analyzer = Analyzer(self.mock_dataset)
        self.assertEqual(analyzer.dataset, self.mock_dataset)

    def test_init_with_invalid_dataset(self):
        """Test initialization raises TypeError with invalid dataset"""
        with self.assertRaises(TypeError) as context:
            Analyzer("not_a_dataset")
        self.assertEqual(str(context.exception), "dataset must be an instance of Dataset.")

    def test_analyze_not_implemented(self):
        """Test analyze method raises NotImplementedError"""
        analyzer = Analyzer(self.mock_dataset)
        with self.assertRaises(NotImplementedError) as context:
            analyzer.analyze()
        self.assertEqual(str(context.exception), "analyze method not implemented.")

