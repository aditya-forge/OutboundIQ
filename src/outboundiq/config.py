"""Paths and limits. The model settings can be overridden with environment variables."""
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DATA_DIR = ROOT / "data"
RUNS_DIR = ROOT / "runs"

MODEL_NAME = "Qwen3-4B (Q4_K_M, llama.cpp)"
MODEL_PATH = Path(os.getenv("OUTBOUNDIQ_MODEL", ROOT / "models" / "Qwen3-4B-Q4_K_M.gguf"))
LLAMA_SERVER = os.getenv("OUTBOUNDIQ_LLAMA_SERVER")
PORT = int(os.getenv("OUTBOUNDIQ_PORT", "8137"))

MAX_STEPS = 10
MAX_BODY_WORDS = 120
