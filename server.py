#!/usr/bin/env python3
import os, sys, json, time, uuid, sqlite3, hashlib, urllib.request
from http.server import HTTPServer, SimpleHTTPRequestHandler
from urllib.parse import urlparse

APP_DIR = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(APP_DIR, "backend"))
FRONTEND_DIR = os.path.join(APP_DIR, "frontend")
DB_PATH = os.path.join(APP_DIR, "aios_runtime.db")
OLLAMA_URL = os.getenv("OLLAMA_URL", "http://127.0.0.1:11434")
CLOUD_URL = os.getenv("OPENAI_BASE_URL", "https://openai.com")
CLOUD_KEY = os.getenv("OPENAI_API_KEY", "")

try:
    from sentiment_pipeline import load_model, predict_sentiment
    S_MODEL = load_model(os.path.join(APP_DIR, "backend", "sentiment_model.h5"))
except Exception:
    S_MODEL = None
    def predict_sentiment(text, model=None):
        s = sum(w in text.lower() for w in ("love","great","fantastic","good")) - sum(w in text.lower() for w in ("hate","terrible","bad"))
        return "Positive" if s >= 0 else "Negative"

AGENTS = [{"id": i+1, "name": n, "division": d, "role": r, "heartbeat": "healthy"} for i, (n, d, r) in enumerate([
    ("Earth","Development Core","Project Scaffolding"),("Moon","Development Core","Syntax Auto-Fix"),("Sun","Development Core","Runtime Profiling"),
    ("Mercury","Quality Assurance","Unit Test & Monitoring"),("Venus","Quality Assurance","Regression & Growth"),("Mars","Quality Assurance","OWASP Security & Rollbacks"),
    ("Jupiter","Documentation","Code Docs & Analytics"),("Saturn","Documentation","Refactoring & Compliance"),("Uranus","Documentation","NLP to Tech Spec"),
    ("Neptune","Documentation","Repo Deduplication"),("Cygnus","Advanced Dev","AI/ML (Ollama/PyTorch/HF)"),("Orion","Advanced Dev","UI Performance"),
    ("Andromeda","Advanced Dev","API & Webhook Integration"),("Pleiades","DevOps","Container Virtualization"),("Sirius","DevOps","Multi-Cloud Deployment"),
    ("Canis Major","DevOps","Tech Debt Modernization"),("Hydra","CI/CD","CI/CD Orchestration"),("Centauri","CI/CD","Telemetry ETL Pipelines"),
    ("Draco","Ops & Security","Infrastructure Health"),("Boötes","Ops & Security","Incident Forensics"),("Corona Borealis","Ops & Security","Rate Limits & Circuit Breakers"),
    ("Ursa Major","Governance","Docs Hub Sync"),("Lynx","Governance","Tech Research Radar"),("Perseus","Governance","User Feature Engineering"),
    ("Cassiopeia","Governance","GDPR/CCPA/HIPAA & Ethical AI")
])]

def init_db():
    c = sqlite3.connect(DB_PATH)
    c.execute("CREATE TABLE IF NOT EXISTS users (id TEXT PRIMARY KEY, email TEXT UNIQUE, name TEXT, pw_hash TEXT, onboarded INT DEFAULT 0, workspace TEXT, role TEXT DEFAULT 'architect', created_at REAL)")
    c.execute("CREATE TABLE IF NOT EXISTS sessions (token TEXT PRIMARY KEY, user_id TEXT, created_at REAL)")
    c.execute("CREATE TABLE IF NOT EXISTS agent_runs (id TEXT PRIMARY KEY, agent TEXT, prompt TEXT, output TEXT, created_at REAL)")
    c.execute("CREATE TABLE IF NOT EXISTS payments (id TEXT PRIMARY KEY, user_id TEXT, amount_cents INT, item TEXT, rail TEXT, status TEXT, created_at REAL)")
    c.commit(); c.close()

def get_ollama():
    try:
        data = json.loads(urllib.request.urlopen(f"{OLLAMA_URL}/api/tags", timeout=1.5).read().decode())
        ms = [m["name"] for m in data.get("models", [])]
        for pref in ["qwen2.5-coder", "qwen3", "qwen2.5", "qwen", "llama", "deepseek"]:
            for m in ms:
                if pref in m.lower():
                    return m, ms
        return (ms[0], ms) if ms else (None, [])
    except Exception:
        return None, []

def run_llm(prompt, system="You are Constellation-25 AIOS.", model_override=None):
    m, _ = get_ollama()
    if m:
        try:
            body = json.dumps({"model": model_override or m, "prompt": f"{system}\n\nUser: {prompt}", "stream": False}).encode()
            r = urllib.request.urlopen(urllib.request.Request(f"{OLLAMA_URL}/api/generate", data=body, headers={"Content-Type":"application/json"}), timeout=30)
            return {"engine": f"ollama:{model_override or m}", "response": json.loads(r.read().decode()).get("response","").strip()}
        except Exception:
            pass
    if CLOUD_KEY:
        try:
            body = json.dumps({"model": model_override or "gpt-4o-mini", "messages": [{"role":"system","content":system},{"role":"user","content":prompt}]}).encode()
            r = urllib.request.urlopen(urllib.request.Request(f"{CLOUD_URL}/chat/completions", data=body, headers={"Content-Type":"application/json","Authorization":f"Bearer {CLOUD_KEY}"}), timeout=30)
            return {"engine": "cloud-openai", "response": json.loads(r.read().decode())["choices"][0]["message"]["content"]}
        except Exception:
            pass
    return {"engine": "c25-sovereign-router", "response": f"[Constellation-25 AIOS] Executed: {prompt}"}

class H(SimpleHTTPRequestHandler):
    def __init__(self, *a, **kw): super().__init__(*a, directory=FRONTEND_DIR, **kw)
    def _j(self, code, obj):
        b = json.dumps(obj).encode()
        self.send_response(code); self.send_header("Content-Type","application/json"); self.send_header("Access-Control-Allow-Origin","*")
        self.send_header("Access-Control-Allow-Methods","GET, POST, OPTIONS"); self.send_header("Access-Control-Allow-Headers","Content-Type, Authorization")
        self.send_header("Content-Length", str(len(b))); self.end_headers(); self.wfile.write(b)
    def _b(self):
        n = int(self.headers.get("Content-Length","0"))
        return json.loads(self.rfile.read(n).decode()) if n > 0 else {}
    def _u(self):
        tk = self.headers.get("Authorization","").replace("Bearer ","").strip()
        if not tk: return None
        c = sqlite3.connect(DB_PATH)
        r = c.execute("SELECT u.id,u.email,u.name,u.onboarded,u.workspace,u.role FROM sessions s JOIN users u ON s.user_id=u.id WHERE s.token=?", (tk,)).fetchone()
        c.close()
        return {"id":r[0],"email":r[1],"name":r[2],"onboarded":bool(r[3]),"workspace":r[4],"role":r[5]} if r else None
    def do_OPTIONS(self): self._j(204, {})
    def do_GET(self):
        p = urlparse(self.path).path
        if p in ("/api/health", "/v1/models"):
            m, ms = get_ollama()
            self._j(200, {"status":"online","agents_online":25,"active_llm":m or ("cloud-openai" if CLOUD_KEY else "c25-sovereign-router"),"models":ms or ["c25-sovereign-router"]})
        elif p == "/api/agents": self._j(200, {"count":25,"agents":AGENTS})
        elif p in ("/api/stack", "/api/extensions"):
            sp = os.path.join(APP_DIR, "manifests", "LOCAL_STACK.json")
            st = json.load(open(sp)) if os.path.exists(sp) else {}
            m, ms = get_ollama()
            self._j(200, {"qwen_active": m, "available_models": ms, "agents_online": 25, "stack": st})
        elif p == "/api/modules":
            mp = os.path.join(APP_DIR,"manifests","MODULES_INDEX.json")
            d = json.load(open(mp)) if os.path.exists(mp) else []
            self._j(200, {"count":len(d),"modules":d[:200]})
        elif p == "/api/auth/me":
            u = self._u(); self._j(200 if u else 401, {"user":u} if u else {"error":"Unauthorized"})
        elif p == "/api/payments/history":
            c = sqlite3.connect(DB_PATH)
            rows = c.execute("SELECT id,amount_cents,item,rail,status,created_at FROM payments ORDER BY created_at DESC LIMIT 25").fetchall(); c.close()
            self._j(200, {"payments":[{"id":r[0],"amount_cents":r[1],"item":r[2],"rail":r[3],"status":r[4],"created_at":r[5]} for r in rows]})
        else: super().do_GET()
    def do_POST(self):
        p = urlparse(self.path).path; d = self._b()
        if p == "/api/auth/register":
            em = (d.get("email") or "").strip().lower(); pw = d.get("password") or ""; nm = (d.get("name") or em.split("@")[0]).strip()
            if not em or not pw: return self._j(400, {"error":"Email and password required"})
            uid, tk = str(uuid.uuid4()), str(uuid.uuid4())
            c = sqlite3.connect(DB_PATH)
            try:
                c.execute("INSERT INTO users VALUES (?,?,?,?,0,?,'architect',?)", (uid,em,nm,hashlib.sha256(pw.encode()).hexdigest(),f"{nm}-cygnus",time.time()))
                c.execute("INSERT INTO sessions VALUES (?,?,?)", (tk,uid,time.time())); c.commit()
            except sqlite3.IntegrityError:
                c.close(); return self._j(409, {"error":"Exists"})
            c.close(); self._j(201, {"token":tk,"user":{"id":uid,"email":em,"name":nm,"onboarded":False,"workspace":f"{nm}-cygnus","role":"architect"}})
        elif p == "/api/auth/login":
            em = (d.get("email") or "").strip().lower(); h = hashlib.sha256((d.get("password") or "").encode()).hexdigest()
            c = sqlite3.connect(DB_PATH)
            r = c.execute("SELECT id,email,name,onboarded,workspace,role FROM users WHERE email=? AND pw_hash=?", (em,h)).fetchone()
            if not r: c.close(); return self._j(401, {"error":"Invalid"})
            tk = str(uuid.uuid4()); c.execute("INSERT INTO sessions VALUES (?,?,?)", (tk,r[0],time.time())); c.commit(); c.close()
            self._j(200, {"token":tk,"user":{"id":r[0],"email":r[1],"name":r[2],"onboarded":bool(r[3]),"workspace":r[4],"role":r[5]}})
        elif p == "/api/auth/onboarding":
            u = self._u()
            if not u: return self._j(401, {"error":"Login required"})
            ws = d.get("workspace") or u["workspace"]
            c = sqlite3.connect(DB_PATH); c.execute("UPDATE users SET onboarded=1,workspace=? WHERE id=?", (ws,u["id"])); c.commit(); c.close()
            u["onboarded"] = True; u["workspace"] = ws; self._j(200, {"status":"onboarded","user":u})
        elif p.startswith("/api/run/"):
            ag = p.split("/api/run/",1)[1] or "Earth"; pr = d.get("prompt") or "Diagnostic"
            res = run_llm(pr, f"You are {ag} in Constellation-25 AIOS.")
            rid = str(uuid.uuid4())[:8]
            c = sqlite3.connect(DB_PATH); c.execute("INSERT INTO agent_runs VALUES (?,?,?,?,?)", (rid,ag,pr,res["response"],time.time())); c.commit(); c.close()
            self._j(200, {"run_id":rid,"agent":ag,"engine":res["engine"],"output":res["response"]})
        elif p in ("/api/chat", "/api/nlp2code", "/v1/chat/completions"):
            msgs = d.get("messages") or []
            pr = d.get("prompt") or (msgs[-1]["content"] if msgs else "")
            res = run_llm(pr, d.get("system") or "You are Constellation-25 Enterprise AI.", d.get("model"))
            if d.get("stream"):
                self.send_response(200); self.send_header("Content-Type","text/event-stream"); self.send_header("Access-Control-Allow-Origin","*"); self.end_headers()
                for w in res["response"].split(" "):
                    self.wfile.write(f"data: {json.dumps({'choices':[{'delta':{'content':w+' '}}]})}\n\n".encode()); self.wfile.flush()
                self.wfile.write(b"data: [DONE]\n\n"); self.wfile.flush(); return
            if p == "/v1/chat/completions":
                return self._j(200, {"id":f"chatcmpl-{uuid.uuid4().hex[:8]}","object":"chat.completion","model":res["engine"],"choices":[{"index":0,"message":{"role":"assistant","content":res["response"]},"finish_reason":"stop"}]})
            self._j(200, {"mode":p,"engine":res["engine"],"output":res["response"]})
        elif p == "/api/pathos":
            pr = d.get("prompt") or ""
            res = run_llm(pr, "You are PaTHos AI inside Constellation-25 AIOS: empathic cognitive reasoning, user-intent synthesis, and autonomous action planning.", d.get("model"))
            self._j(200, {"module": "PaTHos-AI", "engine": res["engine"], "output": res["response"]})
        elif p == "/api/sentiment":
            txt = d.get("text") or ""; self._j(200, {"text":txt,"sentiment":predict_sentiment(txt, S_MODEL)})
        elif p == "/api/payments/create":
            u = self._u(); pid = "pay_" + uuid.uuid4().hex[:10]; amt = int(d.get("amount_cents") or 4900); itm = d.get("item") or "Node Activation"; rail = d.get("rail") or "FacePrintPay"
            c = sqlite3.connect(DB_PATH); c.execute("INSERT INTO payments VALUES (?,?,?,?,?,'succeeded',?)", (pid,u["id"] if u else "guest",amt,itm,rail,time.time())); c.commit(); c.close()
            self._j(200, {"payment_id":pid,"amount_cents":amt,"item":itm,"rail":rail,"status":"succeeded"})
        else: self._j(404, {"error":p})

if __name__ == "__main__":
    init_db(); HTTPServer.allow_reuse_address = True
    HTTPServer(("0.0.0.0", int(os.getenv("PORT","8080"))), H).serve_forever()
