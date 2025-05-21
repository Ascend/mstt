# Copyright (c) 2025-2025, Huawei Technologies Co., Ltd.
# All rights reserved.
#
# Licensed under the Apache License, Version 2.0  (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
# http://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.

import unittest
from unittest.mock import MagicMock, patch

from msprobe.pytorch.hook_module.api_register import (
    tensor_module_forward,
    dist_module_forward,
    npu_module_forward
)


class TestAPIRegister(unittest.TestCase):
    def test_tensor_module_forward(self):
        mock_module = MagicMock()
        mock_module.api_name = "test_name"
        mock_module.api_func.return_value = "test_result"

        args = (1, 2, 3)
        kwargs = {"key": "value"}
        result = tensor_module_forward(mock_module, *args, **kwargs)

        mock_module.api_func.assert_called_once_with(*args, **kwargs)
        self.assertEqual(result, "test_result")

    @patch('msprobe.pytorch.hook_module.api_register.logger.warning')
    def test_basic_dist_module_forward(self, mock_logger):
        mock_module = MagicMock()
        mock_module.api_func.return_value = "test_handle"
        mock_module.api_name = "test_api"

        result = dist_module_forward(mock_module, 1, 2, key="value")
        mock_module.api_func.assert_called_once_with(1, 2, key="value")
        self.assertEqual(result, "test_handle")
        mock_logger.assert_not_called()

    @patch('msprobe.pytorch.hook_module.api_register.logger.warning')
    def test_failed_dist_module_forward(self, mock_logger):
        mock_module = MagicMock()
        mock_module.api_func.side_effect = Exception("test error")
        mock_module.api_name = "test_api"

        result = dist_module_forward(mock_module)

        mock_logger.assert_called_once()
        self.assertIsNone(result)

    def test_dist_module_forward_with_batch_op(self):
        mock_reqs = [MagicMock(), MagicMock()]
        mock_module = MagicMock()
        mock_module.api_func.return_value = mock_reqs
        mock_module.api_name = "batch_isend_irecv"

        result = dist_module_forward(mock_module)

        for req in mock_reqs:
            req.wait.assert_called_once()
        self.assertEqual(result, mock_reqs)


class TestNpuModuleForward(unittest.TestCase):
    def setUp(self):
        self.npu_custom_functions = {
            "custom_func": MagicMock(return_value="custom_result"),
            "gpu_fusion_attention": MagicMock(return_value="gfa_result")
        }

        self.module = MagicMock()
        self.module.api_func.return_value = "test_result"

    def test_with_hook_enabled(self):
        self.module.need_hook = True
        result = npu_module_forward(self.module, 1, 2, key="value")
        self.module.api_func.assert_called_once_with(1, 2, key="value")
        self.assertEqual(result, "test_result")

    def test_with_unknown_api(self):
        self.module.need_hook = False
        self.module.api_name = "unknown_func"
        with patch('msprobe.pytorch.hook_module.api_register.npu_custom_functions', new=self.npu_custom_functions):
            with self.assertRaises(Exception) as context:
                npu_module_forward(self.module, 1, 2, key="value")
        self.assertIn("There is not bench function unknown_func", str(context.exception))

    def test_cuda_device_with_mapping(self):
        self.module.need_hook = False
        self.module.api_name = "npu_fusion_attention"
        self.module.device = 'cuda'

        with patch('msprobe.pytorch.hook_module.api_register.npu_custom_functions', new=self.npu_custom_functions):
            result = npu_module_forward(self.module, 1, 2, key="value")
        self.npu_custom_functions["assert_called_once_with"].assert_called_once_with(1, 2, key="value")
        self.assertEqual(result, "gfa_result")

    def test_cpu_device(self):
        self.module.need_hook = False
        self.module.api_name = "custom_func"
        self.module.device = "cpu"

        with patch('msprobe.pytorch.hook_module.api_register.npu_custom_functions', new=self.npu_custom_functions):
            result = npu_module_forward(self.module, 1, 2, key="value")
        self.npu_custom_functions["custom_func"].assert_called_once_with(1, 2, key="value")
        self.assertEqual(result, "custom_result")

    def test_unsupported_device(self):
        self.module.need_hook = False
        self.module.api_name = "custom_func"
        self.module.device = "unsupported_device"

        with patch('msprobe.pytorch.hook_module.api_register.npu_custom_functions', new=self.npu_custom_functions):
            result = npu_module_forward(self.module, 1, 2, key="value")
        self.module.api_func.assert_called_once_with(1, 2, key="value")
        self.assertEqual(result, "test_result")
