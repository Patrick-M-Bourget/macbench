"""OpenCode driver: one `opencode run` per ticket (pinned 2.4.4, private server, auto-approve within the config's rules,
JSON event stream), isolated from the user's own OpenCode: its own config/data/state/cache under work/opencode-home, no
Claude Code skills or prompts, no updates. tools/fetch-opencode.sh installs the pinned binary."""
import contextlib, json, os, signal, subprocess

import servers
from util import NODE_BIN, ROOT, WORK, cfg

BIN = cfg("MACBENCH_OPENCODE", str(ROOT / "tools/opencode-2.4.4/opencode"))
HOME = WORK / "opencode-home"
CONFIG = ROOT / "harness/opencode/opencode.json"
ERRLOG = {"events.jsonl": "opencode.stderr", "review.jsonl": "review.stderr"}


def version():
    return "opencode 2.4.4 (pinned binary)"


def env():
    e = dict(os.environ, XDG_CONFIG_HOME=str(HOME / "config"), XDG_DATA_HOME=str(HOME / "data"),
             XDG_STATE_HOME=str(HOME / "state"), XDG_CACHE_HOME=str(HOME / "cache"),
             OPENCODE_CONFIG=str(CONFIG), OPENCODE_DISABLE_AUTOUPDATE="1",
             OPENCODE_DISABLE_CLAUDE_CODE="1", OPENCODE_DISABLE_MODELS_FETCH="1", OPENCODE_DISABLE_FREE_MODELS="1",
             OPENCODE_DISABLE_PROJECT_CONFIG="1", MACBENCH_LOCAL_API_KEY=servers.api_key())
    e["PATH"] = ":".join(p for p in (NODE_BIN, "/opt/homebrew/bin", e.get("PATH", "")) if p)
    return e


def run(prompt, m, cwd, d, timeout, session=None, log="events.jsonl"):
    """Returns (final text, rc, stderr tail, info); the event stream is kept in d/<log>.
    With session, continues that session (a follow-up turn) and appends to the log."""
    cmd = [BIN, "run", "--standalone", "--auto", "--archived", "--format", "json",
           "-m", f"{m['provider']}/{m['id']}", "--title", f"macbench {cwd.parent.name}",
           *(["--session", session] if session else []), prompt]
    with open(d / log, "a" if session else "w") as out, open(d / ERRLOG[log], "a" if session else "w") as err:
        p = subprocess.Popen(cmd, cwd=cwd, stdout=out, stderr=err, stdin=subprocess.DEVNULL, env=env(),
                             start_new_session=True, text=True)
        try:
            rc = p.wait(timeout=timeout)
        except subprocess.TimeoutExpired:
            with contextlib.suppress(ProcessLookupError):
                os.killpg(p.pid, signal.SIGKILL)
            p.wait(); rc = "timeout"
    events = []
    for line in (d / log).read_text().splitlines():
        with contextlib.suppress(json.JSONDecodeError):
            events.append(json.loads(line))
    texts = [json.dumps(e) for e in events if "text" in json.dumps(e)[:400]]
    sid = next((e.get("sessionID") for e in events if e.get("sessionID")), session)
    return (texts[-1][-4000:] if texts else ""), rc, (d / ERRLOG[log]).read_text()[-1500:], \
        {"events": len(events), "session": sid}


def calls(d):
    """Tool calls from the event stream: (tool name, input as text). The event schema isn't documented, so this looks for
    any object carrying a tool name and an input."""
    out = []

    def walk(o):
        if isinstance(o, dict):
            name = o.get("tool") or o.get("toolName") or (o.get("name") if "input" in o or "args" in o else None)
            if isinstance(name, str) and ("input" in o or "args" in o or "state" in o):
                inp = o.get("input") or o.get("args") or (o.get("state") or {}).get("input") or {}
                out.append((name, json.dumps(inp, sort_keys=True)))
                return
            for v in o.values():
                walk(v)
        elif isinstance(o, list):
            for v in o:
                walk(v)
    f = d / "events.jsonl"
    for line in (f.read_text().splitlines() if f.exists() else []):
        with contextlib.suppress(json.JSONDecodeError):
            walk(json.loads(line))
    return out
