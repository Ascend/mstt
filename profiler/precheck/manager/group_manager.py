# Copyright (c) 2024 Huawei Technologies Co., Ltd
# All rights reserved.
#
# Licensed under the BSD 3-Clause License  (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
# https://opensource.org/licenses/BSD-3-Clause
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.
import datetime
import os
import logging

import torch
import torch.distributed as dist
from common.singleton import singleton
from common.utils import setup_logging

setup_logging()
@singleton
class GroupManager:
    _initialized = False
    INVAILD_VALUE = -1
    
    def check_env_var(self, var_name, min_val):
        value = os.environ[var_name]
        if value is not None and value.isdigit() and int(value) > min_val:
            return int(value)
        else:
            logging.warning("%s is not set or invalid", var_name)
            sys.exit(INVALID_VALUE)
            
    def __init__(self: any) -> None:
        if not self._initialized:
            self._initialized = True
            self._rank = self.check_env_var('RANK', -1)
            self._local_rank = self.check_env_var('LOCAL_RANK', -1)
            self._world_size = self.check_env_var('WORLD_SIZE', 0)
            self._group_rank = self.check_env_var('GROUP_RANK', 0)
            self._rank_size = self.check_env_var('LOCAL_WORLD_SIZE', 0)
            self._local_group = None
            self._gather_group = None
    
    def get_rank(self):
        return self._rank
    
    def get_local_rank(self):
        return self._local_rank
    
    def get_world_size(self):
        return self._world_size
    
    def get_rank_size(self):
        return self._rank_size
    
    def get_local_group(self):
        if self._local_group is None:
            groups=[x for x in range(self._group_rank * self._rank_size , (self._group_rank+1) * self._rank_size )]
            if self._local_rank == 0:
                logging.info("local groups are : %s", groups)
            self._local_group = dist.new_group(ranks = groups, timeout = datetime.timedelta(seconds=1800))
        return self._local_group
    
    def get_gather_group(self):
        if self._gather_group is None:
            if self._rank_size == 0:
                logging.warning("rank size is 0")
                return INVAILD_VALUE
            groups = [x for x in range(self._world_size) if x % self._rank_size == 0]
            if self._local_rank == 0:
                logging.info("gather groups are : %s", groups)
            self._gather_group = dist.new_group(ranks = groups, timeout = datetime.timedelta(seconds=1800))
        return self._gather_group
        
        