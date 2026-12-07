"""Shared helpers: settings, logging, shell, memory sampling.

Settings come from the environment first, then from local.json at the repo root (not committed; see local.example.json),
then from the defaults given at each call site. local.json also holds per-model overrides (file paths on this machine).
"""
import datetime, json, os, pathlib, re, subprocess, threading

ROOT = pathlib.Path(__file__).resolve().parent.parent
WORK = ROOT / "work"
_LOCAL = ROOT / "local.json"
LOCAL = json.loads(_LOCAL.read_text()) if _LOCAL.exists() else {}
LOG = WORK / "run.log"


def cfg(name, default=None):
    """A setting: environment variable, else local.json "env", else default. `~` is expanded in path-like values."""
    v = os.environ.get(name) or (LOCAL.get("env") or {}).get(name) or default
    return os.path.expanduser(v) if isinstance(v, str) and v.startswith("~") else v


def now():
    return datetime.datetime.now().isoformat(timespec="seconds")


def log(msg):
    line = f"{now()} {msg}"
    print(line, flush=True)
    LOG.parent.mkdir(parents=True, exist_ok=True)
    with open(LOG, "a") as f:
        f.write(line + "\n")


def sh(cmd, cwd=None, timeout=None, env=None):
    return subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, timeout=timeout, env=env)


def child_env():
    """Environment for child processes. Drops a parent Hermes session's variables (profile pin, session ids, delegated-child
    markers) so `hermes -p <profile>` is a clean top-level run, and LLAMA_ARG_* so they cannot leak into llama-server."""
    keep = {"HERMES_HOME", "HERMES_REAL_HOME", "HERMES_TIMEZONE"}
    return {k: v for k, v in os.environ.items()
            if not k.startswith("LLAMA_ARG_") and not (("HERMES" in k) and k not in keep) and k not in ("AI_AGENT",)}


def swapins():
    mm = re.search(r"Swapins:\s+(\d+)", sh(["vm_stat"]).stdout)
    return int(mm.group(1)) if mm else 0


class MemSampler(threading.Thread):
    """Peak physical footprint and resident size of the model server(s), and the lowest system free-memory %, every 15 s.
    phys_footprint undercounts mmap'd weights, so peak_rss_gb is the number to use for mmap-loaded models."""
    def __init__(self):
        super().__init__(daemon=True); self.stop = threading.Event(); self.peak_gb = 0.0; self.peak_rss_gb = 0.0; self.min_free = 100

    def run(self):
        while not self.stop.is_set():
            tot = 0.0; rss = 0.0
            for pid in sh(["pgrep", "-f", r"llama-server.*--alias|splash serve-native"]).stdout.split():
                r = sh(["ps", "-o", "rss=", "-p", pid]).stdout.strip()
                rss += int(r) / 1048576 if r.isdigit() else 0  # KB -> GB
                mm = re.search(r"phys_footprint:\s*([\d.]+)\s*([GM])B", sh(["footprint", "-p", pid]).stdout)
                if mm:
                    tot += float(mm.group(1)) / (1024 if mm.group(2) == "M" else 1)
            self.peak_gb = max(self.peak_gb, round(tot, 2)); self.peak_rss_gb = max(self.peak_rss_gb, round(rss, 2))
            mm = re.search(r"free percentage:\s*(\d+)", sh(["memory_pressure"]).stdout)
            if mm:
                self.min_free = min(self.min_free, int(mm.group(1)))
            self.stop.wait(15)


# Node for the JS projects' checks: the bin directory in MACBENCH_NODE_BIN, else whatever node is on PATH. Put first on
# PATH here, once, so every check, agent and grader inherits it.
NODE_BIN = cfg("MACBENCH_NODE_BIN") or ""
if NODE_BIN and NODE_BIN not in os.environ.get("PATH", "").split(":"):
    os.environ["PATH"] = NODE_BIN + ":" + os.environ.get("PATH", "")
