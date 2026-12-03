#! /bin/bash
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

# Local envs
MASTER_ADDR=localhost
MASTER_PORT=6001
NNODES=1
NODE_RANK=0

# Also indicates NPU per node
NGPUS_PER_NODE=8

export HCCL_WHITELIST_DISABLE=1
export CUDA_DEVICE_MAX_CONNECTIONS=1
export NPU_ASD_ENABLE=0
export ASCEND_LAUNCH_BLOCKING=1

# set hccl timeout time in seconds 不能小于120
export HCCL_CONNECT_TIMEOUT=128

DATE=$(date '+%m%d%H%M%S')
PROFILING_PATH=$1
SCRIPT_PATH=$(realpath "$0")
PARENT_PATH=$(dirname "$SCRIPT_PATH")
export PYTHONPATH=$(dirname $(dirname "$PARENT_PATH")):$PYTHONPATH

echo "--------------------current PROFILING_PATH=$PROFILING_PATH"

mkdir -p ${PROFILING_PATH}
FILE_NAME=${PROFILING_PATH}/p2p_intra_node.csv
LOG_PATH="./logs"
mkdir $LOG_PATH

MASTER_ADDR=$MASTER_ADDR \
MASTER_PORT=$MASTER_PORT \
NNODES=1 \
GPUS_PER_NODE=2 \
NODE_RANK=$NODE_RANK \
FILE_NAME=$FILE_NAME \
python3 ${PARENT_PATH}/p2p_band_profiler.py 2>&1 | tee $LOG_PATH/profiler_$DATE.log
