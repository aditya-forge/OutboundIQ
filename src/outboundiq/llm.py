"""Small local LLM served by llama.cpp on the CPU. No API key and no per-token fee."""
import atexit
import json
import re
import shutil
import subprocess
import time

import requests

from outboundiq.config import LLAMA_SERVER, MODEL_PATH, PORT, ROOT


def find_server():
    """Look at the env variable, then bin/llama, then PATH."""
    if LLAMA_SERVER:
        return LLAMA_SERVER
    for name in ("llama-server.exe", "llama-server"):
        found = next((ROOT / "bin" / "llama").rglob(name), None) or shutil.which(name)
        if found:
            return str(found)
    raise FileNotFoundError("llama-server not found. See the setup steps in README.md")


class LocalLLM:
    device = "cpu"

    def __init__(self):
        if not MODEL_PATH.exists():
            raise FileNotFoundError(f"Model not found at {MODEL_PATH}. See the setup steps in README.md")
        self.server = subprocess.Popen(
            [find_server(), "-m", str(MODEL_PATH), "--host", "127.0.0.1", "--port", str(PORT),
             "-c", "8192", "-np", "1"],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
        atexit.register(self.server.terminate)
        self.url = f"http://127.0.0.1:{PORT}"
        for _ in range(120):
            if self.server.poll() is not None:
                raise RuntimeError("llama-server stopped. Is another copy already using the port?")
            try:
                if requests.get(self.url + "/health", timeout=2).ok:
                    break
            except requests.RequestException:
                pass
            time.sleep(0.5)
        else:
            raise RuntimeError("llama-server did not start in time")
        self.tokens_in = self.tokens_out = 0

    def generate(self, messages, tools=None, max_new_tokens=300):
        r = requests.post(self.url + "/completion", timeout=180, json={
            "prompt": chatml(messages, tools), "n_predict": max_new_tokens, "temperature": 0, "stop": ["<|im_end|>"]})
        r.raise_for_status()
        out = r.json()
        self.tokens_in += out["tokens_evaluated"]
        self.tokens_out += out["tokens_predicted"]
        return out["content"].strip()


TOOL_PROMPT = """

# Tools

You may call one or more functions to assist with the user query.

You are provided with function signatures within <tools></tools> XML tags:
<tools>
%s
</tools>

For each function call, return a json object with function name and arguments within <tool_call></tool_call> XML tags:
<tool_call>
{"name": <function-name>, "arguments": <args-json-object>}
</tool_call>"""


def chatml(messages, tools=None):
    """Build the prompt in Qwen's chat format. The empty think block turns off Qwen3's long reasoning."""
    first = messages[0]["content"]
    if tools:
        first += TOOL_PROMPT % "\n".join(json.dumps(t) for t in tools)
    parts = []
    parts.append(f"<|im_start|>system\n{first}<|im_end|>\n")
    for m in messages[1:]:
        if m["role"] == "tool":
            parts.append(f"<|im_start|>user\n<tool_response>\n{m['content']}\n</tool_response><|im_end|>\n")
        elif m.get("tool_calls"):
            calls = "".join(f"\n<tool_call>\n{json.dumps(c['function'])}\n</tool_call>" for c in m["tool_calls"])
            text = f"\n{m['content']}" if m["content"] else ""
            parts.append(f"<|im_start|>assistant{text}{calls}<|im_end|>\n")
        else:
            parts.append(f"<|im_start|>{m['role']}\n{m['content']}<|im_end|>\n")
    return "".join(parts) + "<|im_start|>assistant\n<think>\n\n</think>\n\n"


def parse_tool_calls(text):
    calls = []
    for chunk in re.findall(r"<tool_call>\s*(.*?)\s*(?:</tool_call>|$)", text, re.S):
        try:
            try:
                c = json.loads(chunk, strict=False)
            except json.JSONDecodeError:
                c = json.loads(chunk + "}", strict=False)  # small models sometimes drop the last brace
            if isinstance(c.get("arguments"), dict):
                calls.append({"name": c["name"], "args": c["arguments"]})
        except (json.JSONDecodeError, KeyError, AttributeError):
            pass
    return calls
