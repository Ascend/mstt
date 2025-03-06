#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# Copyright (c) 2024-2025, Huawei Technologies Co., Ltd.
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

import torch

from msprobe.core.common.const import DistributedCheckConst
from msprobe.pytorch.api_accuracy_checker.common.utils import check_object_type
from msprobe.pytorch.api_accuracy_checker.run_ut.run_ut_utils import get_distributed_args


def mock_broadcast(api_name, input_args, input_kwargs):
    check_object_type(input_args, list)
    check_object_type(input_kwargs, list)
    if len(input_args) < 1 or len(input_kwargs) < 1:
        raise ValueError("input_args and input_kwargs should have at least 1 element")
    
    src = get_distributed_args(api_name, input_args[0], input_kwargs[0], DistributedCheckConst.SRC)
    
    group = get_distributed_args(api_name, input_args[0], input_kwargs[0], DistributedCheckConst.GROUP)
    group_ranks = group.get(DistributedCheckConst.GROUP_RANKS, [])
    if not group_ranks:
        raise ValueError("group_ranks should not be empty")
    real_src = src - min(group_ranks)
    if len(input_args) <= real_src:
        raise ValueError("input_args should have at least {} element".format(real_src + 1))
    
    return input_args[real_src][0]


def mock_reduce(api_name, input_args, input_kwargs):
    check_object_type(input_args, list)
    check_object_type(input_kwargs, list)
    if len(input_args) < 1 or len(input_kwargs) < 1:
        raise ValueError("input_args and input_kwargs should have at least 1 element")
    
    reduce_op = get_distributed_args(api_name, input_args[0], input_kwargs[0], DistributedCheckConst.OP)
    tensors = []
    for i in range(len(input_args)):
        if len(input_args[i]) > 0:
            tensors.append(input_args[i][0])
    reduce_tensor = None
    if not tensors:
        return reduce_tensor
    if reduce_op == DistributedCheckConst.RedOpType_SUM:
        reduce_tensor = torch.stack(tensors).sum(dim=0)
    elif reduce_op == DistributedCheckConst.RedOpType_PRODUCT:
        reduce_tensor = torch.stack(tensors).prod(dim=0)
    elif reduce_op == DistributedCheckConst.RedOpType_MIN:
        reduce_tensor = torch.stack(tensors).min(dim=0).values
    elif reduce_op == DistributedCheckConst.RedOpType_MAX:
        reduce_tensor = torch.stack(tensors).max(dim=0).values
    elif reduce_op == DistributedCheckConst.RedOpType_BAND:
        reduce_tensor = tensors[0].clone()
        if len(tensors) > 1:
            for t in tensors[1:]:
                reduce_tensor &= t
    elif reduce_op == DistributedCheckConst.RedOpType_BOR:
        reduce_tensor = tensors[0].clone()
        if len(tensors) > 1:
            for t in tensors[1:]:
                reduce_tensor |= t
    elif reduce_op == DistributedCheckConst.RedOpType_BXOR:
        reduce_tensor = tensors[0].clone()
        if len(tensors) > 1:
            for t in tensors[1:]:
                reduce_tensor ^= t
        
    return reduce_tensor


def mock_scatter(api_name, input_args, input_kwargs):
    check_object_type(input_args, list)
    check_object_type(input_kwargs, list)
    if len(input_args) < 1 or len(input_kwargs) < 1:
        raise ValueError("input_args and input_kwargs should have at least 1 element")
    
    src = get_distributed_args(api_name, input_args[0], input_kwargs[0], DistributedCheckConst.SRC)
    group = get_distributed_args(api_name, input_args[0], input_kwargs[0], DistributedCheckConst.GROUP)
    group_ranks = group.get(DistributedCheckConst.GROUP_RANKS, [])
    if not group_ranks:
        raise ValueError("group_ranks should not be empty")
    real_src = src - min(group_ranks)
    if len(input_args) <= real_src:
        raise ValueError("input_args should have at least {} element".format(real_src + 1))
    scatter_list = get_distributed_args(api_name, input_args[real_src], input_kwargs[real_src], 
                                        DistributedCheckConst.SCATTER_LIST)
    return scatter_list


def mock_gather(api_name, input_args, input_kwargs):
    check_object_type(input_args, list)
    check_object_type(input_kwargs, list)
    gather_tensor = []
    for data in input_args:
        if len(data) > 0:
            gather_tensor.append(data[0])
    return gather_tensor


def mock_all_gather(api_name, input_args, input_kwargs):
    check_object_type(input_args, list)
    check_object_type(input_kwargs, list)
    gather_tensor = []
    for data in input_args:
        if len(data) > 1:
            gather_tensor.append(data[1])
    return gather_tensor


def mock_all_to_all(api_name, input_args, input_kwargs):
    check_object_type(input_args, list)
    check_object_type(input_kwargs, list)
    input_tensor_list = []
    for data in input_args:
        if len(data) >= 2:
            input_tensor_list.append(data[1])
    world_size = len(input_tensor_list)
    output_tensor_list = []
    for rank in range(world_size):
        output_chunk = []
        for data in input_tensor_list:
            if len(data) <= rank:
                raise ValueError("input_tensor_list should have at least {} element".format(rank + 1))
            output_chunk.append(data[rank])
        output_tensor_list.append(output_chunk)
    return output_tensor_list


def mock_all_to_all_single(api_name, input_args, input_kwargs):
    check_object_type(input_args, list)
    check_object_type(input_kwargs, list)
    input_tensor_list = []
    for data in input_args:
        if len(data) >= 2:
            input_tensor_list.append(data[1])
    if not input_tensor_list:
        return []
    input_tensor = torch.stack(input_tensor_list)
    output_tensor = input_tensor.t()
    output_tensor_list = [tensor.clone() for tensor in output_tensor]
    return output_tensor_list
