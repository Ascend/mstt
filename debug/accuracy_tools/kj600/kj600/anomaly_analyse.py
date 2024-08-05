#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
# Copyright (C) 2022-2024. Huawei Technologies Co., Ltd. All rights reserved.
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
"""

import os
import fcntl
import json
from pathlib import Path
from kj600.utils import print_info_log
from kj600.file_check import (
    change_mode,
    FileCheckConst,
    check_path_before_create,
    FileChecker,
)


class AnomalyDataWriter:

    def __init__(self, dump_path, rank) -> None:
        self.dump_path = dump_path
        self.dump_rank_dir = os.path.join(self.dump_path, f"rank{rank}")
        self.json_path = os.path.join(self.dump_rank_dir, "anomaly.json")

    def init_detected_json(self):
        """初始化落盘文件"""
        check_path_before_create(self.dump_path)
        if not os.path.exists(self.dump_path):
            Path(self.dump_path).mkdir(
                mode=FileCheckConst.DATA_DIR_AUTHORITY, exist_ok=True
            )
        file_check = FileChecker(self.dump_path, FileCheckConst.DIR)
        file_check.common_check()

        if not os.path.exists(self.dump_rank_dir):
            Path(self.dump_rank_dir).mkdir(
                FileCheckConst.DATA_DIR_AUTHORITY, parents=True, exist_ok=True
            )

        if os.path.exists(self.json_path):
            os.remove(self.json_path)
        Path(self.json_path).touch()
        change_mode(self.json_path, FileCheckConst.DATA_FILE_AUTHORITY)

    def write_detected_json(self, anomalies):
        anomalies_json = self._get_anomaly_dict(anomalies)
        print_info_log(f"detected.json is at {self.dump_rank_dir}. ")
        if Path(self.json_path).exists() and os.path.getsize(self.json_path) > 0:
            with open(self.json_path, "r+") as f:
                fcntl.flock(f, fcntl.LOCK_EX)
                data_to_write = json.load(f)
                fcntl.flock(f, fcntl.LOCK_UN)
        else:
            data_to_write = {}
        data_to_write.update(anomalies_json)
        with open(self.json_path, "w+") as f:
            fcntl.flock(f, fcntl.LOCK_EX)
            json.dump(data_to_write, f, indent=1)
            fcntl.flock(f, fcntl.LOCK_UN)

    @staticmethod
    def _get_anomaly_dict(anomalies):
        """将GradAnomalyData列表转换为json
        """
        anomalies_json = {}
        for anomaly in anomalies:
            anomalies_json.update({anomaly.get_key(): anomaly.to_dict()})
        return anomalies_json
    
class AnomalyDataLoader:
    pass