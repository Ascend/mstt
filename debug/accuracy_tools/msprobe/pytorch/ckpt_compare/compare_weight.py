# Copyright (c) 2024, Huawei Technologies Co., Ltd.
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

from typing import Dict
from tqdm import tqdm

from msprobe.core.common.file_utils import save_json
from msprobe.pytorch.common.log import logger
from msprobe.pytorch.ckpt_compare.megatron_loader import load_megatron_weights
from msprobe.pytorch.ckpt_compare.metrics import METRIC_FUNC


def _ckpt_compare_parser(parser):
    parser.add_argument("--ckpt1", default="",
                        help="Path to a checkpoint dir", required=True)
    parser.add_argument("--ckpt2", default="",
                        help="Path to the other checkpoint dir", required=True)
    parser.add_argument("-o", "--out", default="ckpt_compare_out.json",
                        help="Path to the output json file")

# compare 2 checkpoint
def compare_checkpoints(args) -> Dict:
    """Compare weights between two checkpoints using cosine similarity and L2 distance.
    
    Args:
        args: Command line arguments containing:
            ckpt1 (str): Path to first checkpoint directory
            ckpt2 (str): Path to second checkpoint directory 
            out (str): Path to save comparison results JSON file

    Returns:
        Dict: Dictionary containing comparison metrics for each parameter. The dictionary has the following structure:
            {
                "param_name": {
                    "cosine_similarity": float,  # Cosine similarity between parameter tensors
                    "l2_distance": float,        # L2 distance between parameter tensors  
                    "shape": List[int]           # Shape of the parameter tensors
                },
                ...
            }
    """
    ckpt_path1 = args.ckpt1
    ckpt_path2 = args.ckpt2
    output_path = args.out

    # Load both checkpoints
    weights1, meta1 = load_megatron_weights(ckpt_path1)
    weights2, meta2 = load_megatron_weights(ckpt_path2)
    
    # Initialize results dictionary
    results = {}
    
    # Compare weights with matching keys
    common = set(weights1) & set(weights2)
    logger.warning(f'Parameters not in ckpt2: {set(weights1) - set(weights2)}')
    logger.warning(f'Parameters not in ckpt1: {set(weights2) - set(weights1)}')
    for key in tqdm(common):
        tensor1 = weights1[key].float()
        tensor2 = weights2[key].float()

        if tensor1.shape != tensor2.shape:
            print(f"Warning: Shape mismatch for {key}: {tensor1.shape} vs {tensor2.shape}")
            continue
        
        results[key] = {}
        for metric, func in METRIC_FUNC.items():
            try:
                results[key][metric] = func(tensor1, tensor2)
            except Exception as e:
                logger.warning(f'Error when calculate {metric} for reason: {e}')
                raise Exception from e

    # Write results to JSON file
    save_json(output_path, results, indent=4)
    logger.info(f"Comparison results written to {output_path}")
    return results
