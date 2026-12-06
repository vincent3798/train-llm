import os 
import pandas as pd 
import json
from pathlib import Path
import matplotlib.pyplot as plt 
import torch

def readjsonfile(file):
    dits = [] 
    with open(file,"r",encoding="utf-8") as f:
        lines = f.readlines()
    for line in lines :
        try:
            dits.append(json.loads(line.strip()))
        except:pass
    return dits 

def iter_jsonl_batched(file, batch_size=128):
    batch = []
    for item in iter_jsonl(file):
        batch.append(item)
        if len(batch) >= batch_size:
            yield batch
            batch = []
    if batch:               # 处理最后不足一批的剩余数据
        yield batch

def write_json(dits,file):
    with open(file,"w",encoding="utf-8") as f:
        for dit in dits:
            f.write(json.dumps(dit))
    print(f"dits write to {file}") 

def get_homedir():
    current_dir = Path.cwd()
    TRAIN_HOME = current_dir.parent.parent
    os.environ["TRAIN_LLM"] = str(TRAIN_HOME)
    return TRAIN_HOME


    