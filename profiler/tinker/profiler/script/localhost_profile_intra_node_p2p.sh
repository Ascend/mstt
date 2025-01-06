#! /bin/bash

# Local envs
MASTER_ADDR=localhost
MASTER_PORT=6001
NNODES=1
NODE_RANK=0

# Also indicates NPU per node
NGPUS_PER_NODE=8

#WORLD_SIZE="$MA_NUM_GPUS*$MA_NUM_HOSTS"

# self-define, it can be changed to >=10000 port
#MASTER_PORT="41463"

## replace ${MA_JOB_DIR}/code/torch_ddp.py to the actual training script
#PYTHON_SCRIPT=${MA_JOB_DIR}/code/torch_ddp.py
#PYTHON_ARGS=""

export HCCL_WHITELIST_DISABLE=1
export CUDA_DEVICE_MAX_CONNECTIONS=1
export NPU_ASD_ENABLE=0
export ASCEND_LAUNCH_BLOCKING=1

# set hccl timeout time in seconds 不能小于120
export HCCL_CONNECT_TIMEOUT=128

#MODEL_NAME=$1
#MODEL_SIZE=$2
#MAPROF_OUTPATH=$1
DATE=$(date '+%m%d%H%M%S')
PROFILING_PATH=$1

#echo "-------------------current MAPROF_OUTPATH=$MAPROF_OUTPATH"
echo "--------------------current PROFILING_PATH=$PROFILING_PATH"

mkdir -p ${PROFILING_PATH}
FILE_NAME=${PROFILING_PATH}/p2p_intra_node.csv
LOG_PATH="./logs"
mkdir $LOG_PATH

MASTER_ADDR=$MASTER_ADDR \
MASTER_PORT=$MASTER_PORT \
NNODES=1 \
NGPUS_PER_NODE=2 \
NODE_RANK=$NODE_RANK \
FILE_NAME=$FILE_NAME \
python3 ./tinker/profiler/p2p_band_profiler.py 2>&1 | tee $LOG_PATH/profiler_$DATE.log