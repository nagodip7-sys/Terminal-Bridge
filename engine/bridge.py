"""bridge.py v3 - ek hi window: server + live jawab + loop + bridge> prompt.
usage: py -3.10 bridge.py"""
import sys, os, re, json, time, hashlib, subprocess, threading
from collections import deque
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from loop import (WS, STEP1, STARTER, RUN_TIMEOUT, WAIT_TIMEOUT, clean, extract_script,
                  redact, trim, classify, audit, STOPF)

TOKEN, PORT = "step1-token", 8765
EXT_ORIGIN = "chrome-extension://bkcijldfebkfdagbmnomphaijghhghjo"
Q = deque()
CV = threading.Condition()
REPLY = {"seq": 0, "text": ""}   # final jawab
LIVE = {"seq": 0, "text": ""}    # likhte waqt ka jawab

class H(BaseHTTPRequestHandler):
    def _cors(self):
        if self.headers.get("Origin", "") == EXT_ORIGIN:
            self.send_header("Access-Control-Allow-Origin", EXT_ORIGIN)
            self.send_header("Access-Control-Allow-Headers", "X-Bridge-Token, Content-Type")
            self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
            self.send_header("Access-Control-Allow-Private-Network", "true")
            self.send_header("Vary", "Origin")
    def _send(self, obj, code=200):
        b = json.dumps(obj).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(b)))
        self._cors(); self.end_headers(); self.wfile.write(b)
    def _auth(self):
        return (self.headers.get("Host", "") in ("127.0.0.1:%d" % PORT, "localhost:%d" % PORT)
                and self.headers.get("Origin", EXT_ORIGIN) == EXT_ORIGIN
                and self.headers.get("X-Bridge-Token") == TOKEN)
    def _body_text(self):
        n = int(self.headers.get("Content-Length", 0))
        return json.loads(self.rfile.read(n).decode("utf-8")).get("text", "")
    def do_OPTIONS(self):
        self.send_response(204); self._cors()
        self.send_header("Content-Length", "0"); self.end_headers()
    def do_POST(self):
        if not self._auth(): return self._send({"error": "denied"}, 403)
        if self.path == "/say":
            t = self._body_text()
            if t.strip(): Q.append(t)
            return self._send({"queued": len(Q)})
        if self.path in ("/reply", "/live"):
            box = REPLY if self.path == "/reply" else LIVE
            t = self._body_text()
            with CV:
                box["seq"] += 1; box["text"] = t; s = box["seq"]; CV.notify_all()
            return self._send({"seq": s})
        self._send({"error": "not found"}, 404)
    def do_GET(self):
        if not self._auth(): return self._send({"error": "denied"}, 403)
        if self.path == "/next": return self._send({"text": Q.popleft()} if Q else {})
        if self.path == "/reply": return self._send(REPLY if REPLY["seq"] else {})
        self._send({"error": "not found"}, 404)
    def log_message(self, *a): pass

os.system("")  # Windows par ANSI rang on
_G, _R, _Y, _D, _X = "\033[32m", "\033[31m", "\033[33m", "\033[90m", "\033[0m"
_DANGER = re.compile(r"(?i)(Remove-Item|Invoke-WebRequest|Invoke-Expression|Start-Process|Set-ExecutionPolicy|\biex\b|\breg\s|HKLM|HKCU|-Force|\bformat\b|\bdel\s)")
def colorize_script(code):
    out = []
    for l in code.splitlines():
        if re.match(r"\s*#", l): out.append(_G + l + _X)
        elif "BRIDGE-RESULT" in l: out.append(_Y + l + _X)
        else: out.append(_DANGER.sub(lambda m: _R + m.group(0) + _X, l))
    return "\n".join(out)
def colorize_output(t):
    t = re.sub(r"\bOK\b", _G + "OK" + _X, t)
    return re.sub(r"\bFAIL\b", _R + "FAIL" + _X, t)

def start_server():
    srv = ThreadingHTTPServer(("127.0.0.1", PORT), H)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv

def wait_final(seq0):
    """Live lines turant dikhao; final jawab aate hi lauta do (koi extra timer nahi)."""
    n, t0 = 0, time.time()
    while time.time() - t0 < WAIT_TIMEOUT:
        with CV:
            CV.wait(0.5)
            live = LIVE["text"]
            final = REPLY["text"] if REPLY["seq"] > seq0 else None
        lines = live.split("\n")[:-1]
        for l in lines[n:]: print(_D + "  | " + l + _X)
        n = max(n, len(lines))
        if final is not None: return final
    return None

def run_goal(goal, max_steps, auto_medium=False):
    seen = {}
    msg = STARTER + "\n\nMY GOAL: " + goal + "\n\nSTART"
    os.makedirs(STEP1 + r"\blocks", exist_ok=True)
    for step in range(1, max_steps + 1):
        if os.path.exists(STOPF):
            print("STOP file mili, ruk gaya."); audit(step=step, event="STOP"); return
        print("\n--- step %d/%d: chat ko bhej raha hoon ---" % (step, max_steps))
        with CV: seq0 = REPLY["seq"]; LIVE["text"] = ""
        Q.append(msg); t0 = time.time()
        text = wait_final(seq0)
        if text is None: print("TIMEOUT: %ds mein jawab nahi aaya" % WAIT_TIMEOUT); return
        print("[time] jawab: %.1fs" % (time.time() - t0))
        text = clean(text)
        m = re.search(r"^\s*BRIDGE-DONE:.*", text, re.M)
        if m: print(_G + "DONE: " + m.group(0).strip() + _X); return
        m = re.search(r"^\s*BRIDGE-ASK:.*", text, re.M)
        if m: print(_Y + "AI ko insaan chahiye: " + m.group(0).strip() + _X); return
        m = re.search(r"^\s*BRIDGE-CHAT:\s*(.*)", text, re.M | re.S)
        if m: print("AI: " + m.group(1).strip()); return
        code = extract_script(text)
        if not code: print("AI:\n" + text[:1500]); return
        h = hashlib.sha256(code.encode()).hexdigest()
        seen[h] = seen.get(h, 0) + 1
        if seen[h] > 2: print("STOP: same script 2 baar se zyada"); return
        path = STEP1 + r"\blocks\step%d.ps1" % step
        with open(path, "w", encoding="utf-8-sig") as f: f.write(code)
        r = classify(code, WS)
        print("--- script (jo chalegi) ---\n" + colorize_script(code) + "\n---------------------------")
        print("RISK:", r["final"], r["reasons"])
        if r["final"] == "high":
            print(_R + "BLOCKED: high risk, kabhi auto-run nahi." + _X)
            audit(step=step, event="BLOCKED", risk="high", script=path, reasons=r["reasons"]); return
        if r["final"] == "medium" and not auto_medium:
            if input("Medium risk. Chalayein? (y/n): ").strip().lower() != "y":
                print("SKIPPED"); audit(step=step, event="SKIPPED", risk="medium", script=path); return
        print("chal raha hai ..."); t1 = time.time()
        try:
            p = subprocess.run(["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", path],
                               cwd=WS, capture_output=True, text=True, encoding="utf-8",
                               errors="replace", timeout=RUN_TIMEOUT)
            out = p.stdout.strip() + (("\nSTDERR:\n" + p.stderr.strip()) if p.stderr.strip() else "")
            status = "OK" if (p.returncode == 0 and "BRIDGE-RESULT: OK" in p.stdout) else "FAIL (exit %d)" % p.returncode
        except subprocess.TimeoutExpired:
            out, status = "TIMEOUT", "FAIL (timeout)"
        print("--- real output ---\n" + colorize_output(out) + "\n-------------------")
        print("STEP %d %s   [time] script: %.1fs" % (step, status, time.time() - t1))
        audit(step=step, event="run", risk=r["final"], script=path, sha=h[:12], status=status, output=trim(redact(out), 600))
        if status == "OK" and re.search(r"(?m)^\s*#\s*FINAL:\s*yes", code):
            print(_G + "DONE (FINAL script OK, AI ko dobara nahi bheja)" + _X)
            audit(step=step, event="DONE-FINAL"); return
        msg = "STEP %d %s\nREAL OUTPUT:\n%s" % (step, status, trim(redact(out)))
    print("STEP LIMIT poora hua, ruk gaya.")

def main():
    try:
        start_server()
    except OSError as e:
        print("Server start nahi hua (port 8765 busy?). Purani server window band karo.", e); return 1
    max_steps, auto_medium = 5, False
    print("AI Terminal Bridge v3. Commands: /stop /go /steps N /auto on|off /exit")
    print("Server chal raha hai 127.0.0.1:%d. Goal likho aur Enter dabao." % PORT)
    while True:
        try: line = input("\nbridge> ").strip()
        except (EOFError, KeyboardInterrupt): print(); break
        if not line: continue
        if line == "/exit": break
        if line == "/stop":
            open(STOPF, "w").close(); print("STOP file bani. /go se hatao."); continue
        if line == "/go":
            if os.path.exists(STOPF): os.remove(STOPF)
            print("STOP hata diya."); continue
        if line.startswith("/steps"):
            try: max_steps = int(line.split()[1]); print("max steps =", max_steps)
            except Exception: print("usage: /steps 5")
            continue
        if line.startswith("/auto"):
            auto_medium = line.endswith("on"); print("auto medium =", auto_medium); continue
        line = re.sub(r"^(bridge>\s*)+", "", line).strip()
        if not line or line.startswith(("AI Terminal Bridge", "Server chal raha hai")):
            print("Ye banner text hai, goal nahi. Apna goal likho."); continue
        try: run_goal(line, max_steps, auto_medium)
        except KeyboardInterrupt: print("\nrok diya (Ctrl+C).")
        except Exception as e: print("ERROR:", e)
    return 0

if __name__ == "__main__":
    sys.exit(main())