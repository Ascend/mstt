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

import os
import sys

from tinker.utils.logger import logger


def modellink_import():
    modellink_version = os.getenv('ML_VERSION', "1.1")
    modellink_path = os.getenv('ML_PATH', None)
    if modellink_path is None or not os.path.exists(modellink_path):
        raise RuntimeError("ML_PATH is not set")
    sys.path.append(modellink_path)
    try:
        if modellink_version == "1.0":
            from ascendspeed import megatron_adaptor
        if modellink_version >= "1.0.0":
            import mindspeed_llm
            sys.modules['modellink'] = sys.modules['mindspeed_llm']
        else:
            import modellink
        import megatron
    except ModuleNotFoundError as e:
        raise RuntimeError("ML_PATH is not available. Please make sure it is set correctly!") from e
    from tinker.megatron_patch.patch import patch
    logger.info(f'modellink path {modellink_path}')
    patch()
