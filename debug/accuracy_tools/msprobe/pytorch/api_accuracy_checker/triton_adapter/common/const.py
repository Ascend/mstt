# Copyright (c) 2025-2025, Huawei Technologies Co., Ltd.
# All rights reserved.
#
# Licensed under the Apache License, Version 2.0 (the "License");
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


ULP_ERR_MSG = "ERROR: ULP误差不满足标准\n"

accumulative_error_eb_threshold = {
    'torch.float16': 2 ** -20,
    'torch.bfloat16': 2 ** -7,
    'torch.float32': 2 ** -14,
    'default': 2 ** -14
}

ulp_err_threshold = {
    'torch.float32': {
        'mean_ulp_error': 64,
        'ulp_err_proportion': 0.05
    },
    'torch.float16': {
        'ulp_err_proportion': 0.001
    }
}
