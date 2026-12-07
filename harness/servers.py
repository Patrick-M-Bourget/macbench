"""The model list and the local model servers.

models.json lists every model on the page. Cloud models go straight to their provider through the agent harness.
Local models are served one at a time by this module:
  provider "llamabench": a llama.cpp llama-server on MACBENCH_LLAMA_PORT (default 18435)
  provider "splash":     Inco AI's Splash on MACBENCH_SPLASH_PORT (default 18436), with the model's DFlash2 draft
Both listen on 127.0.0.1 only. The provider names match the Hermes profile and OpenCode config (see hermes/profile.md
and opencode/opencode.json).

GGUF files: models.json gives each file name (and its Hugging Face source where known); the file is looked for in
MACBENCH_MODELS (default ~/models). local.json "models" can override any field of a model, e.g. a full "gguf" path or
a llama-server "binary" built for that model."""
import contextlib, json, os, pathlib, re, signal, subprocess, time, urllib.request

import hooks
from util import ROOT, WORK, LOCAL, cfg, child_env, log, now, sh

_models = json.loads((ROOT / "harness/models.json").read_text())["models"]
for _k, _o in (LOCAL.get("models") or {}).items():
    if _k in _models:
        _models[_k] = {**_models[_k], **_o}
MODELS = _models
LOCAL_PROVIDERS = ("llamabench", "splash")

LLAMA_PORT = int(cfg("MACBENCH_LLAMA_PORT", "18435")); LLAMA_URL = f"http://127.0.0.1:{LLAMA_PORT}"
SPLASH_PORT = int(cfg("MACBENCH_SPLASH_PORT", "18436")); SPLASH_URL = f"http://127.0.0.1:{SPLASH_PORT}"
URLS = {"llamabench": LLAMA_URL, "splash": SPLASH_URL}
LLAMA_SERVER = cfg("MACBENCH_LLAMA_SERVER", "llama-server")
SPLASH_BIN = cfg("MACBENCH_SPLASH", "splash")
KEY_FILE = cfg("MACBENCH_API_KEY_FILE")  # optional: llama-server then requires this key
LOGS = WORK / "servers"


def model(key):
    if key not in MODELS:
        raise SystemExit(f"unknown model {key}; one of {', '.join(MODELS)}")
    return MODELS[key]


def is_local(m):
    return m["provider"] in LOCAL_PROVIDERS


def api_key():
    """The key local servers expect ("local" when none is set; Splash ignores it)."""
    return pathlib.Path(KEY_FILE).read_text().strip() if KEY_FILE else "local"


def gguf_path(m):
    return pathlib.Path(m.get("gguf") or pathlib.Path(cfg("MACBENCH_MODELS", "~/models")) / m["file"]).expanduser()


def _pids(port, marker):
    pids = []
    for p in sh(["lsof", "-tiTCP:%d" % port, "-sTCP:LISTEN"]).stdout.split():
        cmd = sh(["ps", "-o", "command=", "-p", p]).stdout
        if marker in cmd and f"--port {port}" in cmd:
            pids.append(int(p))
        else:
            raise RuntimeError(f"port {port} is held by something else: {cmd[:200]}")
    return pids


def _stop(port, marker, name):
    pids = _pids(port, marker)
    for p in pids:
        os.kill(p, signal.SIGTERM)
    for _ in range(60):
        if not _pids(port, marker):
            break
        time.sleep(1)
    else:
        for p in _pids(port, marker):
            os.kill(p, signal.SIGKILL)
        time.sleep(2)
    if pids:
        log(f"{name} on :{port} stopped (pid {pids})")


def stop_llama():
    _stop(LLAMA_PORT, "llama-server", "llama-server")


def stop_splash():
    _stop(SPLASH_PORT, "splash", "splash")


def _spawn(k, cmd):
    (LOGS / k).mkdir(parents=True, exist_ok=True)
    logf = open(LOGS / k / "server.log", "a")
    logf.write(f"\n==== {now()} {' '.join(map(str, cmd))}\n"); logf.flush()
    return subprocess.Popen(cmd, stdout=logf, stderr=subprocess.STDOUT, env=child_env(), start_new_session=True)


def _log_tail(k):
    return (LOGS / k / "server.log").read_text(errors="replace").rsplit("\n==== ", 1)[-1]


def start_llama(k):
    """llama-server for one 'llamabench' model: flash-attn on, q8_0 KV, batch/ubatch 2048, jinja, text only. Context,
    sampling and extra flags come from the model's "server" list. Returns seconds from spawn to a healthy server."""
    m = model(k)
    gguf = gguf_path(m)
    if not gguf.exists() or ("bytes" in m and gguf.stat().st_size != m["bytes"]):
        raise RuntimeError(f"{k}: GGUF missing or incomplete: {gguf}")
    cmd = [str(pathlib.Path(m.get("binary") or LLAMA_SERVER).expanduser()), "--host", "127.0.0.1", "--port", str(LLAMA_PORT),
           *(["--api-key-file", KEY_FILE] if KEY_FILE else []),
           "--alias", m["id"], "--model", str(gguf), "--jinja", "--no-mmproj", "--flash-attn", "on",
           "--cache-type-k", "q8_0", "--cache-type-v", "q8_0", "--batch-size", "2048", "--ubatch-size", "2048",
           "--load-mode", m.get("load_mode", "dio"), "--metrics", "--slots", "--no-webui", "--log-colors", "off"] + m.get("server", [])
    t = time.time(); proc = _spawn(k, cmd)
    log(f"{k}: llama-server starting on :{LLAMA_PORT} (pid {proc.pid}), log {LOGS / k / 'server.log'}")
    for _ in range(600):
        if proc.poll() is not None:
            raise RuntimeError(f"{k}: llama-server exited with {proc.returncode}; see {LOGS / k / 'server.log'}")
        with contextlib.suppress(Exception):
            with urllib.request.urlopen(LLAMA_URL + "/health", timeout=5) as r:
                if r.status == 200:
                    s = round(time.time() - t, 1)
                    time.sleep(3)  # the load-time warm-up can fail on the GPU after /health already answers
                    if re.search(r"Insufficient Memory|backend is in error state", _log_tail(k)):
                        stop_llama(); raise RuntimeError(f"{k}: GPU error at load (out of memory?); see {LOGS / k / 'server.log'}")
                    log(f"{k}: server healthy after {s}s"); return s
        time.sleep(1)
    raise RuntimeError(f"{k}: server not healthy after 10 minutes")


def resolve_draft(spec):
    """'hf:org/name' -> its newest snapshot in the local Hugging Face cache (Splash runs --offline); else a directory."""
    if not spec.startswith("hf:"):
        return pathlib.Path(spec).expanduser()
    org, name = spec[3:].split("/")
    hub = pathlib.Path(cfg("HF_HOME", "~/.cache/huggingface")).expanduser() / "hub"
    snaps = sorted((hub / f"models--{org}--{name}" / "snapshots").glob("*"), key=lambda x: x.stat().st_mtime)
    return snaps[-1] if snaps else None


def start_splash(k):
    """Splash for one 'splash' model: the GGUF with its DFlash2 draft from the HF cache, text only, offline. Sampling and
    forced reasoning effort come from the model's "server" list. Returns seconds from spawn to ready."""
    m = model(k)
    gguf = gguf_path(m); draft = resolve_draft(m["draft"])
    if not gguf.exists() or not draft or not draft.is_dir():
        raise RuntimeError(f"{k}: GGUF or draft missing: {gguf}, {draft}")
    cmd = [SPLASH_BIN, "serve", "--model", "local/" + m["id"], "--model-dir", str(gguf), "--draft-model", str(draft),
           "--served-model-name", m["id"], "--language-only", "--offline", "--no-webui",
           "--host", "127.0.0.1", "--port", str(SPLASH_PORT)] + m.get("server", [])
    t = time.time(); proc = _spawn(k, cmd)
    log(f"{k}: splash starting on :{SPLASH_PORT} (pid {proc.pid}), log {LOGS / k / 'server.log'}")
    for _ in range(900):
        if proc.poll() is not None:
            raise RuntimeError(f"{k}: splash exited with {proc.returncode}; see {LOGS / k / 'server.log'}")
        with contextlib.suppress(Exception):
            with urllib.request.urlopen(SPLASH_URL + "/ready", timeout=5) as r:
                if r.status == 200:
                    s = round(time.time() - t, 1); log(f"{k}: splash ready after {s}s"); return s
        time.sleep(1)
    raise RuntimeError(f"{k}: splash not ready after 15 minutes")


@contextlib.contextmanager
def local_model(k):
    """Serve exactly this model for the duration (one model in memory at a time), then stop it."""
    m = model(k)
    stop_splash(); stop_llama(); hooks.before_load(k)
    load_s = start_llama(k) if m["provider"] == "llamabench" else start_splash(k)
    try:
        with hooks.watch(k):
            yield load_s
    finally:
        stop_llama() if m["provider"] == "llamabench" else stop_splash()
