"""Health checks and start/stop for NInfer (Qwen), ComfyUI, the music worker (MIDI-GPT) and latentexplore.

    python -m mindserver.services model   prints the configured NInfer model (for START-MINDSERVER.bat)
    python -m mindserver.services check   prints a warning if the running NInfer holds the other model
    python -m mindserver.services closewin  closes the service launcher windows (STOP-MINDSERVER.bat)
"""

from __future__ import annotations

import logging
import os
import subprocess
import sys
import threading
import time

import httpx

from .config import Config

log = logging.getLogger("mindserver.services")

NEW_CONSOLE = getattr(subprocess, "CREATE_NEW_CONSOLE", 0)
NINFER_MODELS = ("thinkingcap", "full")     # launch-ninfer.bat's WIN_MODEL values; "" = its own default


def check_qwen(url: str) -> str:
    try:
        r = httpx.get(url.rstrip("/") + "/health", timeout=2)
        return "up" if r.status_code == 200 else f"http {r.status_code}"
    except httpx.HTTPError:
        return "down"


def check_comfy(url: str) -> str:
    try:
        r = httpx.get(url.rstrip("/") + "/system_stats", timeout=2)
        return "up" if r.status_code == 200 else f"http {r.status_code}"
    except httpx.HTTPError:
        return "down"


def check_latent(url: str) -> str:
    """latentexplore (Random AI Prompt Local): its backend answers /api/manage/ping with {"ok":true}.
    If 4173 was taken when it started, it picked a random port, and this reports "down"."""
    try:
        r = httpx.get(url.rstrip("/") + "/api/manage/ping", timeout=2)
        if r.status_code != 200:
            return f"http {r.status_code}"
        return "up" if r.json().get("ok") is True else "unknown"
    except (httpx.HTTPError, ValueError, AttributeError):
        return "down"


def ninfer_running(config: Config) -> tuple[str, str]:
    """(model, context) from the stamps launch-ninfer.bat writes on every start; "" if unknown.
    Both models answer as qwen3.8-27b, so nothing over HTTP tells them apart."""
    logs = os.path.join(os.path.dirname(config["services"]["ninfer_bat"]), "logs")
    out = []
    for name in ("current-model.txt", "current-context.txt"):
        try:
            with open(os.path.join(logs, name), encoding="ascii", errors="replace") as f:
                out.append(f.read().strip())
        except OSError:
            out.append("")
    return out[0], out[1]


def ninfer_mismatch(config: Config) -> str:
    """A warning when the running NInfer holds another model than the setting asks for, else ""."""
    want = config["services"].get("ninfer_model", "").strip()
    have, _ = ninfer_running(config)
    if not want or not have or have == want:
        return ""
    return (f"NInfer is running {have}, but MindServer is set to {want}. It keeps using {have}; "
            "stop NInfer and start it again to switch (another app may be using it).")


def _port(url: str) -> int:
    return int(url.rstrip("/").rsplit(":", 1)[1])


def kill_port(port: int) -> None:
    ps = (f"Get-NetTCPConnection -LocalPort {port} -State Listen -ErrorAction SilentlyContinue | "
          "ForEach-Object { Stop-Process -Id $_.OwningProcess -Force -ErrorAction SilentlyContinue }")
    subprocess.run(["powershell", "-NoProfile", "-Command", ps], capture_output=True,
                   creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))


def launcher_bats(config: Config) -> list[str]:
    """The .bat files whose console windows we open (START-MINDSERVER.bat and the Services tab)."""
    return [b for b in (config["services"].get("ninfer_bat"), config["services"].get("comfy_bat"),
                        config["music"].get("worker_bat"), config["latent"].get("bat")) if b]


def pick_windows(rows: list[tuple[int, str]], bats: list[str]) -> list[int]:
    """PIDs of the cmd.exe processes (rows of (pid, command line)) that run one of `bats`.
    Matched by the launcher's full path in the command line, never by window title: a console
    hosted by Windows Terminal has no title of its own, and the user's own consoles must stay."""
    want = [os.path.normcase(os.path.normpath(b)) for b in bats]
    out = []
    for pid, cmd in rows:
        c = os.path.normcase((cmd or "").replace("/", "\\"))
        if any(w in c for w in want):
            out.append(pid)
    return out


def close_windows(config: Config) -> int:
    """Close the launcher windows left behind (they wait at 'Press any key' once their service has
    stopped).  Kills each matching cmd.exe with its process tree; returns how many were closed."""
    nw = getattr(subprocess, "CREATE_NO_WINDOW", 0)
    ps = ("Get-CimInstance Win32_Process -Filter \"Name='cmd.exe'\" | "
          "ForEach-Object { \"$($_.ProcessId)`t$($_.CommandLine)\" }")
    try:
        r = subprocess.run(["powershell", "-NoProfile", "-Command", ps], capture_output=True, text=True,
                           timeout=30, creationflags=nw)
    except (OSError, subprocess.TimeoutExpired) as e:
        log.warning("could not list the service windows: %s", e)
        return 0
    rows = []
    for line in r.stdout.splitlines():
        pid, _, cmd = line.partition("\t")
        if pid.strip().isdigit():
            rows.append((int(pid), cmd))
    pids = pick_windows(rows, launcher_bats(config))
    for pid in pids:
        subprocess.run(["taskkill", "/PID", str(pid), "/T", "/F"], capture_output=True, creationflags=nw)
    if pids:
        log.info("closed %d service window%s", len(pids), "" if len(pids) == 1 else "s")
    return len(pids)


class Services:
    """Polls both services every few seconds; the server's /ping and the GUI read `status`."""

    def __init__(self, config: Config, on_change=None, interval: float = 3.0):
        self.config = config
        self.status = {"qwen": "unknown", "comfy": "unknown", "music": "unknown", "latent": "unknown"}
        self.on_change = on_change
        self.interval = interval
        threading.Thread(target=self._loop, name="services", daemon=True).start()

    def _loop(self) -> None:
        while True:
            from .music import check_worker
            new = {"qwen": check_qwen(self.config["qwen"]["url"]),
                   "comfy": check_comfy(self.config["comfy"]["url"]),
                   "music": check_worker(self.config["music"]["url"]),
                   "latent": check_latent(self.config["latent"]["url"])}
            if new != self.status:
                if new["qwen"] == "up" and self.status["qwen"] != "up":
                    model, ctx = ninfer_running(self.config)
                    log.info("NInfer is up: %s, context %s", model or "model unknown", ctx or "unknown")
                    warn = ninfer_mismatch(self.config)
                    if warn:
                        log.warning(warn)
                self.status = new
                if self.on_change:
                    self.on_change(dict(new))
            time.sleep(self.interval)

    def start(self, name: str) -> None:
        if name == "latent":
            # launch-desktop.bat `start`s the exe and returns; its own console shows any error (it pauses).
            subprocess.Popen(["cmd", "/c", "call", self.config["latent"]["bat"]], creationflags=NEW_CONSOLE,
                             cwd=os.path.dirname(self.config["latent"]["bat"]) or None)
            return
        if name == "music":
            subprocess.Popen(["cmd", "/c", "start", "Music worker (3090)", "cmd", "/c", "call",
                              self.config["music"]["worker_bat"]], creationflags=NEW_CONSOLE)
            return
        s = self.config["services"]
        bat = s["ninfer_bat"] if name == "qwen" else s["comfy_bat"]
        title = "NInfer (5090)" if name == "qwen" else "ComfyUI (4090)"
        env = os.environ.copy()
        model = s.get("ninfer_model", "").strip()
        if name == "qwen" and model:
            env["WIN_MODEL"] = model            # launch-ninfer.bat lets a caller preset it
        subprocess.Popen(["cmd", "/c", "start", title, "cmd", "/c", "call", bat], creationflags=NEW_CONSOLE, env=env)

    def stop(self, name: str) -> subprocess.Popen | None:
        """Stops a service.  For NInfer it returns the running stop-ninfer.bat (Shut down all waits for it)."""
        if name == "latent":
            # No shutdown endpoint: ending the window's process tree also ends its Node backend.
            subprocess.run(["taskkill", "/IM", self.config["latent"]["exe_name"], "/T", "/F"], capture_output=True,
                           creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        elif name == "qwen":
            return subprocess.Popen(["cmd", "/c", "call", self.config["services"]["ninfer_stop_bat"]],
                                    creationflags=NEW_CONSOLE)
        elif name == "music":
            kill_port(_port(self.config["music"]["url"]))
        else:
            kill_port(_port(self.config["comfy"]["url"]))
        return None


if __name__ == "__main__":
    cfg = Config()
    if sys.argv[1:] == ["model"]:
        print(cfg["services"].get("ninfer_model", "").strip())
    elif sys.argv[1:] == ["check"]:
        msg = ninfer_mismatch(cfg)
        if msg:
            print("WARNING: " + msg)
    elif sys.argv[1:] == ["closewin"]:
        n = close_windows(cfg)
        print(f"Closed {n} service window{'' if n == 1 else 's'}.")
    else:
        print(__doc__)
