import torch
import unittest

from msprobe.pytorch.api_accuracy_checker.run_ut.distributed_bench_function import sort_all_input

class TestSortAllInput(unittest.TestCase):
    def setUp(self):
        self.inputs = [
            torch.tensor([3.0, 2.0, 1.0]),
            torch.tensor([6.0, 5.0, 4.0]),
            torch.tensor([9.0, 8.0, 7.0])
        ]

    def test_normal_case(self):
        # 测试正常情况
        sorted_inputs = sort_all_input(self.inputs)
        expected_sorted_inputs = [
            torch.tensor([9.0, 8.0, 7.0]),
            torch.tensor([6.0, 5.0, 4.0]),
            torch.tensor([3.0, 2.0, 1.0])
        ]
        for result, expected in zip(sorted_inputs, expected_sorted_inputs):
            self.assertTrue(torch.equal(result, expected))

    def test_single_tensor(self):
        # 测试只有一个张量的情况
        single_input = [torch.tensor([2.0])]
        sorted_inputs = sort_all_input(single_input)
        self.assertTrue(torch.equal(sorted_inputs[0], single_input[0]))

    def test_empty_list(self):
        # 测试输入为空列表的情况
        with self.assertRaises(IndexError):
            sort_all_input([])

    def test_inconsistent_shapes(self):
        # 测试输入张量形状不一致的情况
        inconsistent_inputs = [
            torch.tensor([3.0, 2.0, 1.0]),
            torch.tensor([6.0, 5.0])
        ]
        with self.assertRaises(RuntimeError):
            sort_all_input(inconsistent_inputs)
