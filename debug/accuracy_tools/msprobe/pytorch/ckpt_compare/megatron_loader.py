# Copyright (c) 2025, Huawei Technologies Co., Ltd.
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

import os
import re
from typing import Dict, Tuple
from collections import defaultdict
import torch
from msprobe.pytorch.common.log import logger
from msprobe.core.common.utils import recursion_depth_decorator
from msprobe.core.common.file_utils import check_file_or_directory_path, FileOpen
from msprobe.pytorch.common.utils import load_pt

try:
    import megatron
except ImportError:
    logger.warning('megatron is not in PYTHONPATH.'
                   'May meet error when loading a megatron ckpt.')


COLUMN_PARALLEL_PARAMS = ['linear_qkv', 'linear_fc1', 'word_embeddings.weight']
ARGS = 'args'
LAYER_IDX_PATTERN = re.compile('layers\.(\d+)\.')
EXPERT_IDX_PATTERN = re.compile('experts\.(\d+)\.')

@recursion_depth_decorator('')
def  _get_parameter(weights, prefix = ''):
    for k, v in weights.items():
        name = '.'.join([prefix, k]).strip('.')
        if isinstance(v, dict):
            yield from _get_parameter(v, prefix=name)
        elif isinstance(v, torch.Tensor):
            yield name, v


def _map_to_mcore_local_names(param_name: str) -> str:
    """Map parameter names to mcore + local transformer implementation names."""
    mcore_local_map = {
        'self_attention.linear_qkv.layer_norm_': 'input_layernorm.',  # transformer_engine.LayerNormParallelLinear
         # lagacy local
        'language_model.': '', 
        'encoder': 'decoder',
        '.input_norm.': '.input_layernorm.',
        'query_key_value': 'linear_qkv',
        '.dense.': '.linear_proj.',
        'post_attention_norm': 'pre_mlp_layernorm',
        'dense_h_to_4h': 'linear_fc1',
        'dense_4h_to_h': 'linear_fc2',
        'mlp.local_experts': 'mlp.experts.local_experts',
        'final_norm': 'final_layernorm',
        'word_embeddings_for_head': 'output_layer'
    }
    for other_name, mcore_local_name in mcore_local_map.items():
        param_name = param_name.replace(other_name, mcore_local_name)
    
    return param_name


def _parse_real_layer_idx(key, num_layers_per_stage, pp_size, pp_rank):
    """Map local (virtual) pipeline stage layer index to global layer index.
    
    For virtual pipeline parallel, each pipeline stage is further divided into virtual stages.
    The global layer index needs to account for both pipeline stage and virtual stage.
    
    Args:
        param_name (str): Parameter name containing layer index
        num_layers_per_stage (int): Number of layers per pipeline stage
        pp_size (int): Pipeline parallel size
        
    Returns:
        int: Global layer index accounting for both pipeline and virtual pipeline stages
    """
    # Extract local layer index from parameter name
    layer_match = re.search(LAYER_IDX_PATTERN, key)
    param_name, vpp_stage = key.split('/')
    if not layer_match:
        return param_name
    
    local_layer_idx = int(layer_match.group(1))
    vpp_stage = int(vpp_stage)
    
    # Calculate global layer index based on pipeline stage and virtual stage
    real_layer_idx = local_layer_idx + (pp_size * vpp_stage + pp_rank) * num_layers_per_stage
    
    return param_name.replace(f'layers.{local_layer_idx}', f'layers.{real_layer_idx}')


def _parse_real_expert_idx(param_name, num_experts_per_rank, exp_rank):
    """Map local expert index to global expert index. TODO: shared expert
    
    For expert parallel, experts are distributed across ranks. This function maps
    the local expert index on a rank to its global index across all ranks.
    
    Args:
        param_name (str): Parameter name containing local expert index
        num_experts_per_rank (int): Number of experts on each rank
        exp_rank (int): Expert parallel rank
        
    Returns:
        str: Parameter name with local expert index replaced by global expert index
    """
    # Extract local layer index from parameter name
    expert_match = re.search(EXPERT_IDX_PATTERN, param_name)
    if not expert_match:
        return param_name
    
    local_expert_idx = int(expert_match.group(1))
    # Calculate global layer index based on pipeline stage and virtual stage
    real_experts_idx = local_expert_idx + exp_rank * num_experts_per_rank
    
    return param_name.replace(f'experts.{local_expert_idx}', f'experts.{real_experts_idx}')


def _consolidate_tp_weights(weights: Dict) -> Dict:
    """Consolidate weights from different tensor parallel ranks into combined tensors.
    
    Args:
        weights: Dictionary of weights with rank information in keys
        
    Returns:
        Dict: Consolidated weights without rank information
    """
    consolidated = {}
    for key, tensors in weights.items():    
        if any([name in key for name in COLUMN_PARALLEL_PARAMS]):
            # Column parallel - concatenate along input dimension (dim 0)
            combined = torch.cat(tensors, dim=0)
        elif "linear_proj.weight" in key or "linear_fc2.weight" in key:
            # Row parallel - concatenate along output dimension (dim 1)
            combined = torch.cat(tensors, dim=1)
        else:
            # For other params, verify identical and use first
            if all(torch.allclose(tensors[0], t) for t in tensors[1:]):
                combined = tensors[0]
            else:
                logger.warning(f"Inconsistent values for {key} across TP ranks")
                combined = tensors[0]
    
        consolidated[key] = combined
    return consolidated


def parse_args(checkpoint_dir: str) -> Tuple[int, int, int]:
    """Parse tensor, pipeline and expert parallel sizes from checkpoint filenames.
    
    Args:
        checkpoint_dir (str): Directory containing checkpoint files
        
    Returns:
        Tuple[int, int, int]: (tensor_parallel_size, pipeline_parallel_size, expert_parallel_size)
    """
    # Find all rank directories
    rank_dirs = [d for d in os.listdir(checkpoint_dir) if d.startswith('mp_rank_')]
    
    if not rank_dirs:
        raise ValueError(f"No checkpoint rank directories found in {checkpoint_dir}")
    
    ckpt = load_pt(os.path.join(checkpoint_dir, rank_dirs[0], 'model_optim_rng.pt'), to_cpu=True, weights_only=False)

    return ckpt[ARGS]


def load_megatron_weights(checkpoint_path: str) -> Tuple[Dict, Dict]:
    """Load Megatron parallel checkpoint weights into a single dictionary.
    
    Args:
        checkpoint_path (str): Base checkpoint directory path
        iteration (int, optional): Specific iteration to load. If None, loads latest

    Returns:
        Tuple[Dict, Dict]: (combined_weights, metadata)
        - combined_weights: Dict with weights from all ranks, keys include rank info
        - metadata: Dict with checkpoint metadata and configuration
    """
    # Find latest iteration if not specified
    iteration = None
    latest_iteration = None
    tracker_file = os.path.join(checkpoint_path, "latest_checkpointed_iteration.txt")
    if os.path.exists(tracker_file):
        with FileOpen(tracker_file, 'r') as f:
            iteration = latest_iteration = int(f.read().strip())
    else:
        match = re.findall('iter_([\d]{7})', checkpoint_path)
        if match:
            iteration = int(match[0])

    # Checkpoint directory for this iteration
    if latest_iteration:
        checkpoint_path = os.path.join(checkpoint_path, f'iter_{iteration:07d}')
    if not os.path.exists(checkpoint_path):
        raise ValueError(f"Checkpoint directory not found: {checkpoint_path}")

    # Parse parallel sizes from checkpoint directory structure
    args = parse_args(checkpoint_path)
    tp_size = args.tensor_model_parallel_size
    pp_size = args.pipeline_model_parallel_size
    exp_size = args.expert_model_parallel_size
    # Initialize containers
    combined_weights = {}
    metadata = {
        'iteration': iteration,
        'checkpoint_path': checkpoint_path,
        'parallel_config': {
            'tensor_parallel_size': tp_size,
            'pipeline_parallel_size': pp_size,
            'expert_parallel_size': exp_size
        }
    }

    # Load checkpoints from all ranks
    for exp_rank in range(exp_size):
        num_layers_per_pipeline_stage = 0
        for pp_rank in range(pp_size):
            tp_partition = defaultdict(list)
            for tp_rank in range(tp_size):
                # Construct checkpoint path based on parallel ranks
                if pp_size > 1:
                    rank_dir = f'mp_rank_{tp_rank:02d}_{pp_rank:03d}'
                else:
                    rank_dir = f'mp_rank_{tp_rank:02d}'
                
                if exp_size > 1:
                    rank_dir = f'{rank_dir}_{exp_rank:03d}'
                
                ckpt_file = os.path.join(checkpoint_path, rank_dir, 'model_optim_rng.pt')
                
                if not os.path.exists(ckpt_file):
                    logger.warning(f"Checkpoint file not found: {ckpt_file}")
                    continue

                try:
                    # Load checkpoint
                    state_dict = load_pt(ckpt_file, to_cpu=True, weights_only=False)
                    
                    # Store metadata from first checkpoint
                    if ARGS in state_dict and not metadata.get(ARGS):
                        metadata[ARGS] = state_dict[ARGS]

                    # Process model weights
                    if 'model' in state_dict:
                        model_weights = state_dict['model']
                        vpp_stage = 0
                        
                        for key, value in _get_parameter(model_weights):
                            key = _map_to_mcore_local_names(key)
                            tp_partition[f"{key}/{vpp_stage}"].append(value)

                    elif 'model0' in state_dict:
                        #vpp enabled
                        vpp_size = 0
                        while f'model{vpp_size}' in state_dict:
                            vpp_size += 1
                        for vpp_stage in range(vpp_size):
                            model_weights = state_dict[f'model{vpp_stage}']
                            for key, value in _get_parameter(model_weights):
                                key = _map_to_mcore_local_names(key)
                                tp_partition[f"{key}/{vpp_stage}"].append(value)

                except Exception as e:
                    logger.error(f"Error loading {ckpt_file}: {e}")
            
            if not num_layers_per_pipeline_stage:
                match = [re.findall(LAYER_IDX_PATTERN, key) for key in tp_partition.keys()]
                layer_idx = [int(i[0]) for i in match if i]
                num_layers_per_pipeline_stage = max(layer_idx) + 1

            consolidated_weight = _consolidate_tp_weights(tp_partition)
            for key, value in consolidated_weight.items(): 
                key = _parse_real_layer_idx(key, num_layers_per_pipeline_stage, pp_size, pp_rank)
                if args.num_experts:
                    key = _parse_real_expert_idx(key, args.num_experts // exp_size, exp_rank)
                combined_weights[key] = value



    logger.info(f"Loaded checkpoint from iteration {iteration}")
    logger.info(f"Found {len(combined_weights)} total parameters across all ranks")

    return combined_weights, metadata
