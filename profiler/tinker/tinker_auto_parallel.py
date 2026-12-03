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

import sys
from pathlib import Path

current_dir = Path(__file__).resolve()
tinker_parent_dir = current_dir.parent.parent
if tinker_parent_dir not in sys.path:
    sys.path.append(str(tinker_parent_dir))

from tinker.profiler import profile_space
from tinker.search import optimize, cost_model
from tinker.utils.config import parse_args, check_args


# 主函数
def main():
    args = parse_args()
    check_args(args)
    profile_space.run(args)
    optimize.run(args)
    cost_model.run(args)


if __name__ == '__main__':
    main()
