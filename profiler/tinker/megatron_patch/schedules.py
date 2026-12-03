# -------------------------------------------------------------------------
#  This file is part of the MindStudio project.
# Copyright (c) 2025 Huawei Technologies Co.,Ltd.
#
# MindStudio is licensed under Mulan PSL v2.
# You can use this software according to the terms and conditions of the Mulan PSL v2.
# You may obtain a copy of Mulan PSL v2 at:
#
#          http://license.coscl.org.cn/MulanPSL2
#
# THIS SOFTWARE IS PROVIDED ON AN "AS IS" BASIS, WITHOUT WARRANTIES OF ANY KIND,
# EITHER EXPRESS OR IMPLIED, INCLUDING BUT NOT LIMITED TO NON-INFRINGEMENT,
# MERCHANTABILITY OR FIT FOR A PARTICULAR PURPOSE.
# See the Mulan PSL v2 for more details.
# -------------------------------------------------------------------------

import torch
from torch.autograd.variable import Variable


def custom_backward(custom_output, custom_grad_output):
    """
    Directly call C++ autograd engine
    """
    if not custom_output.numel() == 1:
        raise RuntimeError("output should be pseudo-'freed' in schedule, to optimize memory")

    if not isinstance(custom_output, torch.Tensor):
        raise RuntimeError("There has an error that output == '%s' ." % type(custom_output).__name__)

    if not isinstance(custom_grad_output, (torch.Tensor, type(None))):
        raise RuntimeError("There has an error that grad_output == '%s' ." % type(custom_grad_output).__name__)

    # To Handle scalar output, will exit if not valid
    if custom_grad_output is None:
        if not custom_output.numel() == 1:
            raise RuntimeError("There has an error that implicit grad requires scalar output .")
        custom_grad_output = torch.ones_like(custom_output, memory_format=torch.preserve_format)

    # Engine for call C++ interface [ see torch/csrc/autograd/python_engine.cpp]
    Variable._execution_engine.run_backward(
        accumulate_grad=True,
        inputs=tuple(),
        keep_graph=True,
        tensors=(custom_output,),
        grad_tensors=(custom_grad_output,),
        create_graph=False,
        allow_unreachable=True)
