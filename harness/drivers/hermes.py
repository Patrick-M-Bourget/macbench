"""Hermes driver: one `hermes -p <profile> -z PROMPT` run per ticket, with the file and terminal tools.

`hermes -z` is only a client: the turn runs inside the profile's gateway, and killing the client detaches without
stopping it ("Detached; accepted work continues at the gateway"). So a timeout also sends the gateway's
session.interrupt (hermes_cancel.py), and no ticket starts while a turn of the profile is still alive.

The profile (default "bench", MACBENCH_HERMES_PROFILE) must exist; hermes/profile.md describes it. Session ids, tool
calls and the endpoints each run used are read from the profile's state.db and agent.log."""
import contextlib, json, os, pathlib, re, shutil, signal, sqlite3, subprocess, time

import hooks, servers
from util import cfg, child_env, log, sh

H = pathlib.Path(cfg("HERMES_HOME", "~/.hermes")).expanduser()
PROFILE = cfg("MACBENCH_HERMES_PROFILE", "bench")
DB = H / "profiles" / PROFILE / "state.db"
AGENT_LOG = H / "profiles" / PROFILE / "logs/agent.log"
CANCEL_PY = pathlib.Path(__file__).with_name("hermes_cancel.py")
PROVIDER_FAIL = re.compile(r"returned a server error on all \d+ attempts|Provider said:|Provider has been unresponsive|"
                           r"Gateway draining|Gateway unavailable|could not connect to the gateway")


def version():
    try:
        return (sh(["hermes", "--version"]).stdout.strip().splitlines() or ["?"])[0]
    except FileNotFoundError:
        return "hermes not installed"


def db(sql, args=()):
    con = sqlite3.connect(f"file:{DB}?mode=ro", uri=True, timeout=30)
    try:
        return con.execute(sql, args).fetchall()
    finally:
        con.close()


def hermes_python():
    """The interpreter Hermes runs on (it carries Hermes' dependencies; hermes_cancel.py needs them and Python 3.10+):
    MACBENCH_HERMES_PYTHON, else found by following the `hermes` launcher's `exec` lines (installs nest a launcher or two)."""
    if cfg("MACBENCH_HERMES_PYTHON"):
        return cfg("MACBENCH_HERMES_PYTHON")
    exe = shutil.which("hermes")
    for _ in range(3):
        if not exe:
            break
        with contextlib.suppress(OSError, UnicodeDecodeError):
            mm = re.search(r"exec (\S+)", pathlib.Path(exe).read_text()[:600])
            if not mm:
                break
            exe = mm.group(1)
            if re.search(r"python3[\d.]*$", exe):
                return exe
    raise RuntimeError("can't find the Python that Hermes runs on; set MACBENCH_HERMES_PYTHON")


def live_turns():
    """Gateway turns of the profile not yet settled: {session_id: status}."""
    return dict(db("select target_session_id, status from session_admissions where status in ('queued','started','unknown')"))


def interrupt(sids):
    code = ("import sys, runpy; sys.path.insert(0, %r); import hermes_bootstrap; sys.argv = ['hermes_cancel.py', 'interrupt'] + %r; "
            "runpy.run_path(%r, run_name='__main__')" % (str(H / "hermes-agent"), list(sids), str(CANCEL_PY)))
    env = {**child_env(), "HERMES_HOME": str(H / "profiles" / PROFILE)}
    r = sh([hermes_python(), "-I", "-c", code], timeout=120, env=env)
    return r.stdout.strip() or r.stderr.strip()[-400:]


def cancel_live_turns(why, wait_s=180):
    """Interrupt every unsettled turn of the profile and wait until the gateway has settled them; refuse to go on otherwise."""
    live = live_turns()
    if not live:
        return
    log(f"gateway: {len(live)} turn(s) still alive ({why}): {', '.join(f'{s[:14]}={st}' for s, st in live.items())}; interrupting")
    for line in interrupt(live).splitlines():
        log(f"gateway: interrupt -> {line[:300]}")
    for _ in range(wait_s // 3):
        if not live_turns():
            log("gateway: no turn alive"); return
        time.sleep(3)
    raise RuntimeError(f"turns still alive in the gateway after interrupt: {live_turns()}; refusing to start the next ticket")


def session_endpoints(sid, model_id):
    """base_url(s) the gateway used for this session, from the profile's agent.log: proof of which server answered.
    The 'client created ... base_url=' lines carry a thread name, not the session id, so this takes every line from just
    before the session's first tagged line to its last one (cancel_live_turns guarantees no other turn runs then) and
    keeps base_urls that are local or that the run's model used. Only 'client created' lines count: 'retired/closed'
    lines name older cached clients."""
    try:
        with open(AGENT_LOG, "rb") as fh:
            fh.seek(max(0, AGENT_LOG.stat().st_size - 20_000_000))
            lines = fh.read().decode(errors="replace").splitlines()
    except OSError:
        return []
    idx = [i for i, l in enumerate(lines) if sid in l]
    if not idx:
        return []
    urls = set()
    for l in lines[max(0, idx[0] - 3): idx[-1] + 1]:
        if "client created" not in l:
            continue
        for u in re.findall(r"base_url=(\S+)", l):
            if "127.0.0.1" in u or "localhost" in u or f"model={model_id}" in l:
                urls.add(u)
    return sorted(urls)


def run(prompt, m, cwd, usage, toolsets=None, timeout=1800):
    """One run. Returns (stdout, rc, stderr tail, info); info has the session id(s) and the endpoint(s) they used."""
    cancel_live_turns("before a run")
    hooks.before_turn(m)
    cmd = ["hermes", "-p", PROFILE] + (["-t", toolsets] if toolsets else []) + \
          ["-z", prompt, "-m", m["id"], "--provider", m["provider"], "--usage-file", str(usage)]
    t0 = time.time()
    p = subprocess.Popen(cmd, cwd=cwd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, env=child_env(),
                         start_new_session=True)
    try:
        out, err = p.communicate(timeout=timeout); rc = p.returncode; err = err[-1500:]
    except subprocess.TimeoutExpired:
        with contextlib.suppress(ProcessLookupError):
            os.killpg(p.pid, signal.SIGKILL)
        out, _ = p.communicate(); rc = "timeout"; err = f"timed out after {timeout} s"
    # one ticket runs at a time, so every session of the profile started since t0 is this run's
    sids = [s for (s,) in db("select id from sessions where started_at >= ? order by started_at", (t0 - 2,))]
    if rc == "timeout":
        log(f"timeout after {timeout} s: client killed; interrupting gateway session(s) {sids}")
    cancel_live_turns("after a run" if rc != "timeout" else "timed-out run")
    eps = sorted({u for s in sids for u in session_endpoints(s, m["id"])})
    info = {"sessions": sids, "endpoints": eps}
    if rc != 0 and PROVIDER_FAIL.search((out or "") + "\n" + (err or "")):
        info["provider_error"] = True
    info.update(hooks.after_turn(m))
    want = servers.URLS.get(m["provider"])
    if want and eps and any(not u.startswith(want) for u in eps):
        info["wrong_endpoint"] = True
        log(f"WRONG ENDPOINT: {m['id']} run used {eps}, expected {want}")
    return out, rc, err, info


def calls(sids):
    """Tool calls of the run's sessions: (tool name, arguments as text)."""
    out = []
    for sid in sids:
        for (tc,) in db("select tool_calls from messages where session_id = ? and tool_calls is not null", (sid,)):
            try:
                for c in json.loads(tc or "[]"):
                    f = c.get("function") or {}
                    out.append((f.get("name"), f.get("arguments") or ""))
            except json.JSONDecodeError:
                pass
    return out
