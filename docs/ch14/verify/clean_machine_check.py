"""Clean-machine check of the handover steps: copy the repository tree to a new empty folder, make a new virtual environment, and follow
docs/ch14/handover/HANDOVER.md from the first command to a plan on the running server.

    python docs/ch14/verify/clean_machine_check.py [--model] [--out docs/ch14/data/clean_machine_check.json]

The copy leaves out .git, any virtual environment, caches, the top-level data folder (so the bus index and the database are built from nothing) and
the .env file. It is a copy of the working tree, not a git clone: use it before the chapter's changes are committed. Records each step with
its result and time. The routing key is passed through only if the machine has one (the check also runs without it).
"""
import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
import urllib.parse
import urllib.request
import http.cookiejar
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
STEPS = []


def run(cmd, cwd, env=None, timeout=1800):
    t0 = time.time()
    p = subprocess.run(cmd, cwd=str(cwd), env=env, capture_output=True, text=True, timeout=timeout, encoding="utf-8", errors="replace")
    return p, round(time.time() - t0, 1)


def clean(text):
    """No local user name or folder in what is recorded."""
    return re.sub(r"[A-Za-z]:\Users\[^\s;)]*?eco14_clean_[A-Za-z0-9_]+", "<temporary folder>", text)


def step(name, result, seconds=None):
    result = clean(result)
    STEPS.append({"step": name, "result": result + ("" if seconds is None else " (%.0f s)" % seconds)})
    print("-", name, ":", result, flush=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=str(ROOT / "docs" / "ch14" / "data" / "clean_machine_check.json"))
    ap.add_argument("--model", action="store_true", help="also start with the local model on")
    args = ap.parse_args()
    work = Path(tempfile.mkdtemp(prefix="eco14_clean_"))
    proj = work / "TEAM-6"
    base_ignore = shutil.ignore_patterns(".git", ".venv", "venv", "__pycache__", ".env", ".claude", "*.pyc", "node_modules")

    def ignore(directory, names):
        skip = set(base_ignore(directory, names))
        if Path(directory).resolve() == ROOT and "data" in names:
            skip.add("data")  # only the top-level data folder (the database and the bus index); docs/*/data belongs to the repository
        return skip

    shutil.copytree(ROOT, proj, ignore=ignore)
    step("copy the repository tree to a new folder", "%s files, no .git, no data folder, no .env" % sum(1 for _ in proj.rglob("*") if _.is_file()))
    p, s = run([sys.executable, "-m", "venv", ".venv"], proj)
    step("python -m venv .venv", "exit %d" % p.returncode, s)
    py = str(proj / ".venv" / "Scripts" / "python.exe") if os.name == "nt" else str(proj / ".venv" / "bin" / "python")
    p, s = run([py, "-m", "pip", "install", "-r", "requirements.txt"], proj)
    step("pip install -r requirements.txt", "exit %d, %d packages installed" % (p.returncode, len(re.findall(r"Successfully installed (.*)", p.stdout + p.stderr)[0].split()) if re.findall(r"Successfully installed (.*)", p.stdout + p.stderr) else 0), s)
    env = dict(os.environ, PYTHONIOENCODING="utf-8", ECOCOMMUTE_DB=str(work / "app.sqlite"))
    p, s = run([py, "-m", "src.update_transit"], proj, env)
    step("python -m src.update_transit", "exit %d; %s" % (p.returncode, (p.stdout.strip().splitlines() or ["no output"])[-1][:140]), s)
    p, s = run([py, "-m", "unittest", "discover", "-s", "tests", "-t", "."], proj, env)
    tail = (p.stderr.strip().splitlines() or [""])
    ran = re.search(r"Ran (\d+) tests", p.stderr)
    ok = re.search(r"^(OK.*|FAILED.*)$", p.stderr, re.M)
    step("python -m unittest discover -s tests -t .", "%s tests, %s" % (ran.group(1) if ran else "?", ok.group(1) if ok else tail[-1]), s)
    p, s = run([py, "-m", "src.manage", "create-user", "cleanuser", "--generate", "--consent"], proj, env)
    pw = re.search(r"[Pp]assword[^:\n]*:\s*(\S+)", p.stdout)
    step("python -m src.manage create-user cleanuser --generate --consent", "exit %d; password printed once: %s" % (p.returncode, "yes" if pw else "no"), s)
    p, s = run([py, "-m", "src.manage", "create-invite", "--label", "first group"], proj, env)
    code = re.search(r"Invite code:\s*(\S+)", p.stdout)
    step("python -m src.manage create-invite --label \"first group\"", "exit %d; code printed once: %s" % (p.returncode, "yes" if code else "no (output: %s)" % p.stdout.strip()[:80]), s)
    port = 5791
    senv = dict(env)
    if args.model:
        senv["ECOCOMMUTE_EXPLAINER"] = "local"
    log = open(work / "server.log", "w", encoding="utf-8")
    srv = subprocess.Popen([py, "-m", "src.main_web", "--port", str(port)], cwd=str(proj), env=senv, stdout=log, stderr=subprocess.STDOUT)
    base = "http://127.0.0.1:%d" % port
    try:
        up = False
        t0 = time.time()
        for _ in range(120):
            try:
                urllib.request.urlopen(base + "/login", timeout=2).read()
                up = True
                break
            except Exception:
                time.sleep(0.5)
        step("python -m src.main_web (the log-in page answers)", "yes" if up else "NO", time.time() - t0)
        banner = (work / "server.log").read_text(errors="replace")
        step("start-up lines", "; ".join(l.strip()[:90] for l in banner.splitlines()[:5] if l.strip()))
        jar = http.cookiejar.CookieJar()
        op = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(jar))

        def get(path):
            with op.open(base + path, timeout=60) as r:
                return r.status, r.read().decode("utf-8", "replace")

        def post(path, data):
            with op.open(urllib.request.Request(base + path, data=urllib.parse.urlencode(data, doseq=True).encode()), timeout=60) as r:
                return r.status, r.read().decode("utf-8", "replace")

        tok = lambda page: re.search(r'name="csrf_token" value="([^"]+)"', get(page)[1]).group(1)  # noqa: E731
        post("/login", {"csrf_token": tok("/login"), "username": "cleanuser", "password": pw.group(1) if pw else "", "next": "/"})
        t0 = time.time()
        st, page = post("/", {"csrf_token": tok("/"), "origin": "Upson Hall", "destination": "Ithaca Commons", "when": "2026-12-02T09:00", "have": ["bike"]})
        secs = time.time() - t0
        text = re.sub(r"\s+", " ", re.sub(r"(?s)<[^>]+>", " ", re.sub(r"(?is)<(script|style).*?</\1>", " ", page)))
        step("sign in and plan Upson Hall to Ithaca Commons", "status %d in %.2f s; recommendation shown: %s; source, version, one-way convention on the page: %s" % (
            st, secs, "Recommended" in text, all(k in text for k in ("EPA GHG Emission Factors Hub", "epa-hub-2025-01", "one-way"))))
        jar2 = http.cookiejar.CookieJar()
        op2 = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(jar2))
        with op2.open(base + "/register", timeout=60) as r:
            reg = r.read().decode("utf-8", "replace")
        token2 = re.search(r'name="csrf_token" value="([^"]+)"', reg).group(1)
        with op2.open(urllib.request.Request(base + "/register", data=urllib.parse.urlencode({"csrf_token": token2, "username": "newperson", "password": "a good password", "confirm": "a good password",
                                                                                              "invite": code.group(1) if code else "", "consent": "1", "website": ""}).encode()), timeout=60) as r:
            reg_status, reg_url, reg_page = r.status, r.geturl(), r.read().decode("utf-8", "replace")
        step("open /register and create an account with the invite code and consent", "status %d, landed on %s, signed in: %s" % (reg_status, reg_url.replace(base, ""), "Compare my options" in reg_page or "Sign out" in reg_page or "Log out" in reg_page))
        st2, page2 = post("/confirm", {"csrf_token": tok("/"), "origin": "Upson Hall", "destination": "Ithaca Commons", "mode": "walk", "date": datetime.now().strftime("%Y-%m-%d"), "when": "2026-12-02T09:00", "have": ["bike"]})
        step("confirm a way", "status %d; saved figure shown: %s" % (st2, "saved about" in page2))
        p, s = run([py, "-m", "src.manage", "backup"], proj, env)
        step("python -m src.manage backup", (p.stdout.strip().splitlines() or ["no output"])[-1][:140])
    finally:
        srv.terminate()
        try:
            srv.wait(10)
        except subprocess.TimeoutExpired:
            srv.kill()
        log.close()
    out = {"when": datetime.now().strftime("%Y-%m-%d %H:%M"), "folder": "a new temporary folder", "python": sys.version.split()[0], "steps": STEPS,
           "note": "The routing key %s and the local model was %s." % ("was present" if os.environ.get("ORS_API_KEY") else "was absent", "on" if args.model else "off")}
    Path(args.out).write_text(json.dumps(out, indent=1), encoding="utf-8")
    shutil.rmtree(work, ignore_errors=True)
    print("written", args.out)


if __name__ == "__main__":
    main()
