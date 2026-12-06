import os 
import sys
import torch 
from pathlib import Path 

# 设置项目根目录
current_dir = Path.cwd()
os.environ["TRAIN_LLM"] = str(current_dir.parent.parent.parent)
sys.path.append(str(os.getenv("TRAIN_LLM")))

import transformers
import math, torch, torch.nn.functional as F
from torch import nn
from transformers.activations import ACT2FN
from transformers import PreTrainedModel, GenerationMixin, PretrainedConfig
from transformers.modeling_outputs import MoeCausalLMOutputWithPast
from utils.tools import readjsonfile,write_json,iter_jsonl_batched





