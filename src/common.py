"""Outils partages : configuration, graine, chemins."""
import argparse
import json
import random
from pathlib import Path

import numpy as np
import torch

ROOT = Path(__file__).resolve().parents[1]


def load_config(default):
    p = argparse.ArgumentParser()
    p.add_argument("--config", default=default)
    p.add_argument("--threads", type=int, default=0, help="limite de threads CPU")
    a = p.parse_args()
    if a.threads:
        torch.set_num_threads(a.threads)
    cfg = json.loads((ROOT / a.config).read_text(encoding="utf8"))
    seed_all(cfg["seed"])
    return cfg


def seed_all(s):
    random.seed(s)
    np.random.seed(s)
    torch.manual_seed(s)


def device():
    return "cuda" if torch.cuda.is_available() else "cpu"


def outdir(*parts):
    d = ROOT.joinpath(*parts)
    d.mkdir(parents=True, exist_ok=True)
    return d


def save_json(path, obj):
    Path(path).write_text(json.dumps(obj, indent=2, ensure_ascii=False), encoding="utf8")
