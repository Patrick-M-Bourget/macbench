#!/usr/bin/env python3
"""Gallery of what each model built for a build ticket. Usage: capture.py SET TASK-ID [--port N] [--only HARNESS/MODEL ...]

For every run dir work/runs/<SET>/<harness>/<model>/<TASK-ID> that has a (non-smoke) row in results/<SET>/runs.jsonl:
  1. fresh clone of the project at the task's start (verify.start_state: set tag + setup.patch), in work/gallery/tmp
  2. apply diff.patch, then copy in the files the run created but never `git add`ed (diff.patch is `git diff <start>`,
     which leaves untracked files out), taken from the run's repo/ minus the hidden tests
  3. npm ci, vite build, vite preview on a private port
  4. headless Chromium (the project's own Playwright): open the task's capture URL, press Enter, let a small bot play
     for a few seconds while Playwright records video; screenshot mid-game
  5. ffmpeg: video -> <harness>-<model>.gif (~480 px wide, <= 2 MB) and .mp4; otherwise keep the .webm
Writes work/gallery/<SET>/<game>/ (game = task id after the last '-build-'/'-') plus manifest.json. One capture at a time.

The page script is generic: it goes to task.json's capture.url (with ?test=1 dropped so the game runs in real time),
and drives the game through window.arcade if it exposes `items`/`basket`-style state, else taps left/right."""
import json, os, pathlib, shutil, signal, subprocess, sys, time, urllib.request

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import verify  # noqa: E402

ROOT = HERE.parent
ENV = dict(os.environ, PLAYWRIGHT_SKIP_BROWSER_DOWNLOAD="1",
           PLAYWRIGHT_BROWSERS_PATH=str(pathlib.Path.home() / "Library/Caches/ms-playwright"))
CLIP_S = 7

# Runs inside node with the clone's node_modules on NODE_PATH. argv: url out_dir clip_seconds game_id
PAGE_JS = r"""
const { chromium } = require('@playwright/test');
const [url, out, clipS, gameId] = process.argv.slice(2);
(async () => {
  const browser = await chromium.launch();
  const vw = 1100, vh = 800;
  const ctx = await browser.newContext({ viewport: { width: vw, height: vh },
    recordVideo: { dir: out, size: { width: vw, height: vh } } });
  const page = await ctx.newPage();
  const t0 = Date.now();
  const errors = [];
  page.on('pageerror', e => errors.push(String(e).slice(0, 300)));
  const res = { url, errors };
  try { await page.goto(url, { waitUntil: 'load', timeout: 15000 }); } catch (e) { errors.push('goto: ' + e); }
  await page.waitForTimeout(800);
  res.hook = await page.evaluate(() => { const a = window.arcade; return a ? { game: a.game, scene: a.scene && a.scene() } : null; }).catch(() => null);
  res.game_present = !!(res.hook && res.hook.game === gameId);
  const canvas = await page.$('canvas');
  res.canvas = canvas ? await canvas.boundingBox() : null;
  res.title = await page.title();
  res.heading = await page.evaluate(() => (document.querySelector('h1,h2') || {}).textContent || '').catch(() => '');
  res.clip_start = (Date.now() - t0) / 1000;
  await page.waitForTimeout(1000);  // a second of the title screen
  await page.keyboard.press('Enter');
  const end = Date.now() + clipS * 1000 - 1000, shotAt = Date.now() + clipS * 600;
  let shot = false, flip = 0;
  while (Date.now() < end) {
    const move = await page.evaluate(() => {
      const a = window.arcade; if (!a || !a.state) return 'blind';
      if (a.scene && a.scene() === 'title') return 'start';
      let s; try { s = a.state(); } catch (e) { return 'blind'; }
      if (!s || !Array.isArray(s.items) || typeof s.basket !== 'number') return 'blind';
      const order = [...s.items].sort((x, y) => y.y - x.y);
      if (!order.length) return null;
      const n = order[0]; let t = s.basket;
      if (n.kind !== 'wasp') t = n.lane;
      else { const f = order.find(it => it.kind !== 'wasp'); if (f && f.lane !== n.lane) t = f.lane; else if (s.basket === n.lane) t = n.lane > 0 ? n.lane - 1 : 1; }
      return t < s.basket ? 'left' : t > s.basket ? 'right' : null;
    }).catch(() => 'blind');
    if (move === 'start') await page.keyboard.press('Enter');
    else if (move === 'left') await page.keyboard.press('ArrowLeft');
    else if (move === 'right') await page.keyboard.press('ArrowRight');
    else if (move === 'blind') { await page.keyboard.press(flip++ % 4 < 2 ? 'ArrowLeft' : 'ArrowRight'); await page.waitForTimeout(250); }
    if (!shot && Date.now() >= shotAt) { await page.screenshot({ path: out + '/shot.png' }); shot = true; }
    await page.waitForTimeout(60);
  }
  if (!shot) await page.screenshot({ path: out + '/shot.png' });
  res.final = await page.evaluate(() => { const a = window.arcade; try { return a ? { scene: a.scene(), state: a.state() } : null; } catch (e) { return String(e); } }).catch(() => null);
  if (res.final && res.final.state && Array.isArray(res.final.state.items)) res.final.state.items = res.final.state.items.length + ' items';
  const video = page.video();
  await ctx.close();
  res.video = video ? await video.path() : null;
  await browser.close();
  require('fs').writeFileSync(out + '/result.json', JSON.stringify(res, null, 1));
})().catch(e => { console.error(e); process.exit(1); });
"""


def sh(cmd, cwd, log=None, timeout=600, env=ENV):
    p = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, timeout=timeout, env=env)
    if log:
        with open(log, "a") as f:
            f.write(f"$ {' '.join(map(str, cmd))}\nrc={p.returncode}\n{p.stdout[-4000:]}\n{p.stderr[-4000:]}\n")
    return p


def runs_for(set_id, task):
    rows = {}
    for line in (ROOT / "results" / set_id / "runs.jsonl").read_text().splitlines():
        r = json.loads(line)
        if r["task"] == task and r.get("label") != "smoke":
            rows[(r.get("harness", "hermes"), r["model"])] = r  # latest row wins
    out = []
    for d in sorted((ROOT / "work" / "runs" / set_id).glob(f"*/*/{task}")):
        key = (d.parent.parent.name, d.parent.name)
        if key in rows:
            out.append((key, d, rows[key]))
    return out


def overlay_untracked(run_repo, clone, hidden, log):
    """Copy files the run created but never added to git (they are missing from diff.patch)."""
    if not (run_repo / ".git").exists():
        return []
    files = sh(["git", "ls-files", "--others", "--exclude-standard"], run_repo).stdout.split()
    files = [f for f in files if f not in hidden]
    for f in files:
        (clone / f).parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(run_repo / f, clone / f)
    with open(log, "a") as fh:
        fh.write(f"untracked files copied from run repo: {files}\n")
    return files


def wait_http(url, secs=30):
    for _ in range(secs * 4):
        try:
            urllib.request.urlopen(url, timeout=2)
            return True
        except Exception:
            time.sleep(0.25)
    return False


def to_gif_mp4(webm, start, crop, base, log):
    """webm -> base.gif (~480 px, <= 2 MB) and base.mp4. crop = canvas box or None. Returns the file names made."""
    if not shutil.which("ffmpeg"):
        shutil.copy2(webm, base.with_suffix(".webm"))
        return [base.with_suffix(".webm").name]
    cf = ""
    if crop:
        x, y, w, h = (int(round(crop[k])) for k in ("x", "y", "width", "height"))
        cf = f"crop={w - w % 2}:{h - h % 2}:{x}:{y},"
    trim = ["-ss", f"{max(start - 0.2, 0):.2f}", "-t", str(CLIP_S), "-i", str(webm)]
    made = []
    p = sh(["ffmpeg", "-y", "-loglevel", "error", *trim, "-vf", f"{cf}scale=trunc(iw/2)*2:trunc(ih/2)*2",
            "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "23", "-movflags", "+faststart", "-an", str(base.with_suffix(".mp4"))],
           base.parent, log)
    if p.returncode == 0:
        made.append(base.with_suffix(".mp4").name)
    gif = base.with_suffix(".gif")
    for width, fps, colors in ((480, 15, 128), (480, 12, 64), (400, 10, 48), (320, 8, 32)):
        vf = (f"{cf}fps={fps},scale={width}:-1:flags=lanczos,split[a][b];[a]palettegen=max_colors={colors}:stats_mode=diff[p];"
              f"[b][p]paletteuse=dither=bayer:bayer_scale=4")
        p = sh(["ffmpeg", "-y", "-loglevel", "error", *trim, "-vf", vf, "-loop", "0", str(gif)], base.parent, log)
        if p.returncode == 0 and gif.stat().st_size <= 2_000_000:
            made.append(gif.name)
            break
    return made


def capture(set_id, task, t, key, run_dir, row, out_dir, tmp, port, game_id):
    harness, model = key
    name = f"{harness}-{model}"
    log = out_dir / "logs" / f"{name}.log"
    log.parent.mkdir(parents=True, exist_ok=True)
    log.write_text("")
    entry = {"model": model, "harness": harness, "pass": row.get("pass"), "minutes": row.get("minutes"),
             "capped": row.get("capped"), "status": None, "files": [], "note": ""}
    clone = tmp / name
    _, clone = verify.start_state(set_id, task, clone)
    try:
        patch = run_dir / "diff.patch"
        if patch.stat().st_size:
            p = sh(["git", "apply", "--whitespace=nowarn", str(patch)], clone, log)
            if p.returncode != 0:
                entry.update(status="patch-failed", note=p.stderr.strip()[:300])
                return entry
        extra = overlay_untracked(run_dir / "repo", clone, set(t.get("hidden_tests", [])), log)
        entry["note"] = f"diff.patch {patch.stat().st_size} B + {len(extra)} untracked file(s) from run repo"
        if sh(["npm", "ci", "--prefer-offline", "--no-audit", "--no-fund", "--loglevel=error"], clone, log).returncode:
            entry.update(status="build-failed", note=entry["note"] + "; npm ci failed")
            return entry
        if sh(["npx", "vite", "build"], clone, log).returncode:
            entry.update(status="build-failed", note=entry["note"] + "; vite build failed (see logs/)")
            return entry
        srv = subprocess.Popen(["npx", "vite", "preview", "--port", str(port), "--strictPort"], cwd=clone, env=ENV,
                               stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True)
        try:
            if not wait_http(f"http://localhost:{port}/"):
                entry.update(status="build-failed", note=entry["note"] + "; preview server didn't come up")
                return entry
            url = t["capture"]["url"].replace("&test=1", "").replace("?test=1&", "?").replace("?test=1", "")
            work = tmp / f"{name}-pw"
            work.mkdir(exist_ok=True)
            js = tmp / "page.cjs"
            js.write_text(PAGE_JS)
            p = sh(["node", str(js), f"http://localhost:{port}{url}", str(work), str(CLIP_S), game_id], clone, log,
                   env=dict(ENV, NODE_PATH=str(clone / "node_modules")))
            if p.returncode or not (work / "result.json").exists():
                entry.update(status="capture-failed", note=entry["note"] + "; playwright script failed (see logs/)")
                return entry
            res = json.loads((work / "result.json").read_text())
            with open(log, "a") as f:
                f.write(json.dumps(res, indent=1) + "\n")
            shutil.copy2(work / "shot.png", out_dir / f"{name}.png")
            entry["files"].append(f"{name}.png")
            entry["files"] += to_gif_mp4(res["video"], res["clip_start"], res["canvas"] if res["game_present"] else None,
                                         out_dir / name, log)
            entry["status"] = "ok" if res["game_present"] else "game-missing"
            entry["final"] = res.get("final")
            if res["errors"]:
                entry["page_errors"] = res["errors"][:5]
            return entry
        finally:
            os.killpg(srv.pid, signal.SIGTERM)
            srv.wait(timeout=10)
    finally:
        shutil.rmtree(clone, ignore_errors=True)
        shutil.rmtree(tmp / f"{name}-pw", ignore_errors=True)


def main():
    args = sys.argv[1:]
    port = 4391
    if "--port" in args:
        i = args.index("--port"); port = int(args[i + 1]); del args[i:i + 2]
    only = None
    if "--only" in args:
        i = args.index("--only"); only = set(args[i + 1:]); del args[i:]
    set_id, task = args
    t = json.loads((ROOT / "tasks" / set_id / task / "task.json").read_text())
    game_id = t["capture"]["url"].split("/play/")[1].split("?")[0] if "/play/" in t["capture"]["url"] else task.rsplit("-", 1)[-1]
    out_dir = ROOT / "work" / "gallery" / set_id / game_id
    out_dir.mkdir(parents=True, exist_ok=True)
    tmp = ROOT / "work" / "gallery" / "tmp"
    tmp.mkdir(parents=True, exist_ok=True)
    mf = out_dir / "manifest.json"
    old = {(e["harness"], e["model"]): e for e in json.loads(mf.read_text())["runs"]} if mf.exists() else {}
    for key, d, row in runs_for(set_id, task):
        if only and f"{key[0]}/{key[1]}" not in only:
            continue
        print(f"capturing {key[0]}/{key[1]} ...", flush=True)
        try:
            e = capture(set_id, task, t, key, d, row, out_dir, tmp, port, game_id)
        except Exception as ex:  # keep going: one bad run shouldn't stop the gallery
            e = {"model": key[1], "harness": key[0], "pass": row.get("pass"), "minutes": row.get("minutes"),
                 "status": "capture-failed", "files": [], "note": repr(ex)[:300]}
        print(f"  -> {e['status']}: {e['files']} {e.get('note', '')}", flush=True)
        old[key] = e
        mf.write_text(json.dumps({"set": set_id, "task": task, "game": game_id, "url": t["capture"]["url"],
                                  "runs": sorted(old.values(), key=lambda e: (e["harness"], e["model"]))}, indent=1))
    shutil.rmtree(tmp, ignore_errors=True)
    print(f"manifest: {mf}")


if __name__ == "__main__":
    main()
