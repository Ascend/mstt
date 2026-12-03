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
import csv


def main():
    all_data_size_mb = []
    for i in range(11):
        data_size_mb = 2 ** i
        all_data_size_mb.append(data_size_mb)
    all_bandwidth_gb_per_second = [
        3, 6, 9, 12, 15, 17, 18, 18, 18, 19, 19
    ]
    result_file = os.environ.get("FILE_NAME", "p2p_intra_node.csv")
    with open(result_file, "a+") as f:
        f_csv = csv.writer(f)
        f_csv.writerow(all_data_size_mb)
        f_csv.writerow(all_bandwidth_gb_per_second)


if __name__ == "__main__":
    main()
