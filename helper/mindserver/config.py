"""MindServer settings (helper\\settings.json)."""

from __future__ import annotations

import json
import os
import threading

from .dither import DitherSettings

HELPER_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PROJECT_DIR = os.path.dirname(HELPER_DIR)
SETTINGS_PATH = os.path.join(HELPER_DIR, "settings.json")
DATA_DIR = os.path.join(HELPER_DIR, "data")

DEFAULTS = {
    "server": {
        "host": "0.0.0.0",
        "port": 8286,
        "token": "",                      # optional shared secret (X-Token header / ?t=)
    },
    "qwen": {
        "url": "http://127.0.0.1:1234",
        "model": "",                      # blank = first model from /v1/models
        "effort_chat": "low",               # none | low | medium | xhigh (per request)
        "effort_enhance": "medium",
        "effort_vision": "low",
        "temperature": 0.0,                 # 0 = the model's own default
        "max_tokens": 4000,                 # thinking uses this budget too
        "draw_enhance": False,              # also run the enhancer on prompts from <draw> in chat
        "tools": True,                      # chat uses tool calls (draw_picture, ...); False = <draw> tags
    },
    "comfy": {
        "url": "http://127.0.0.1:8188",
        "workflow": "workflows/krea2_tandy.json",
        "steps": 8,
        "shortside": 768,
        "lora_on": True,
        "lora_strength": 1.0,
        # Per-workflow steps/shortside/lora_on/lora_strength (key = "workflow"); a missing value
        # falls back to the flat ones above (settings from before profiles).  A profile may also
        # hold "model" (the chosen UNET, "" = the workflow's own) and "models": {unet: {steps...}},
        # whose missing values fall back to the workflow's.
        "profiles": {
            "workflows/krea2_fine_v5.json": {"steps": 12},
        },
    },
    "services": {
        "ninfer_bat": r"H:\Ninfer Qwen\launch-ninfer.bat",
        "ninfer_stop_bat": r"H:\Ninfer Qwen\stop-ninfer.bat",
        "ninfer_model": "thinkingcap",    # thinkingcap | full | "" = launch-ninfer.bat's own WIN_MODEL
        "comfy_bat": os.path.join(PROJECT_DIR, "run_comfy_image.bat"),
    },
    "music": {
        "url": "http://127.0.0.1:8287",     # the MIDI-GPT worker (RTX 3090)
        "worker_bat": os.path.join(PROJECT_DIR, "Labtext2midi", "launch-music-worker.bat"),
        "effort_spec": "low",               # Qwen effort for turning a description into a song spec
    },
    "latent": {                             # latentexplore (Random AI Prompt Local): random picture prompts
        "url": "http://127.0.0.1:4173",     # its API; if 4173 was taken it picked another port (see its Providers tab)
        "bat": r"H:\latentexplore\launch-desktop.bat",
        "exe_name": "Random AI Prompt Local.exe",
        "tool": True,                       # offer Qwen the random_picture tool while latentexplore is up
        "timeout": 180,                     # seconds for the prompt + Auto-fix (NInfer) calls
    },
    "search": {                             # web search in chat (search.py, needs "tools")
        "enabled": True,
        "node": "node",                     # Node.js for the MCP server in helper\mcp
        "count": 5,                         # results per search
        "max_chars": 6000,                  # per search result / page sent to Qwen
        "max_rounds": 3,                    # searches/page reads in one reply before Qwen must answer
        "timeout": 20,
    },
    "dither": DitherSettings(engine="pillow", method="floyd-steinberg").to_dict(),
}


PROFILE_KEYS = ("steps", "shortside", "lora_on", "lora_strength")


def _merge(base: dict, over: dict) -> dict:
    out = dict(base)
    for k, v in over.items():
        if isinstance(v, dict) and isinstance(out.get(k), dict):
            out[k] = _merge(out[k], v)
        else:
            out[k] = v
    return out


class Config:
    def __init__(self, path: str = SETTINGS_PATH):
        self.path = path
        self.lock = threading.Lock()
        self.data = _merge(DEFAULTS, {})
        self.load()

    def load(self) -> None:
        if os.path.exists(self.path):
            with open(self.path, encoding="utf-8") as f:
                self.data = _merge(DEFAULTS, json.load(f))

    def save(self) -> None:
        with self.lock:
            tmp = self.path + ".tmp"
            with open(tmp, "w", encoding="utf-8") as f:
                json.dump(self.data, f, indent=2)
            os.replace(tmp, self.path)

    def __getitem__(self, key):
        return self.data[key]

    def comfy_model(self, workflow: str | None = None) -> str:
        """The UNET chosen for a workflow (default: the active one); "" = the workflow's own."""
        c = self.data["comfy"]
        return c["profiles"].get(workflow or c["workflow"], {}).get("model", "") or ""

    def set_comfy_model(self, workflow: str, model: str) -> None:
        self.data["comfy"]["profiles"].setdefault(workflow, {})["model"] = model or ""

    def comfy_profile(self, workflow: str | None = None, model: str | None = None) -> dict:
        """steps, shortside, lora_on, lora_strength for a workflow (default: the active one) and
        model (default: the one chosen for that workflow)."""
        c = self.data["comfy"]
        workflow = workflow or c["workflow"]
        prof = c["profiles"].get(workflow, {})
        p = {k: c[k] for k in PROFILE_KEYS}
        p.update({k: v for k, v in prof.items() if k in PROFILE_KEYS})
        model = self.comfy_model(workflow) if model is None else model
        if model:
            p.update({k: v for k, v in prof.get("models", {}).get(model, {}).items() if k in PROFILE_KEYS})
        return p

    def set_comfy_profile(self, workflow: str, model: str = "", **values) -> None:
        """Store values for a workflow, or for one model in it (model != "")."""
        prof = self.data["comfy"]["profiles"].setdefault(workflow, {})
        if model:
            prof = prof.setdefault("models", {}).setdefault(model, {})
        prof.update({k: v for k, v in values.items() if k in PROFILE_KEYS})

    def dither_settings(self) -> DitherSettings:
        return DitherSettings.from_dict(self.data["dither"])
