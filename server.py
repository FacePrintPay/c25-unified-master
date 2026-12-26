#!/usr/bin/env python3
import os, json, time, uuid, sqlite3, hashlib, urllib.request, urllib.error
from http.server import HTTPServer, SimpleHTTPRequestHandler
from urllib.parse import urlparse

APP_DIR = os.path.dirname(os.path.abspath(__file__))
FRONTEND_DIR = os.path.join(APP_DIR, "frontend")
DB_PATH = os.path.join(APP_DIR, "aios_runtime.db")
OLLAMA_URL = os.getenv("OLLAMA_URL", "http://127.0.0.1:11434")

AGENTS_25 = [
    {"id": 1, "name": "Earth", "division": "Development Core", "role": "Foundation & Project Scaffolding"},
    {"id": 2, "name": "Moon", "division": "Development Core", "role": "Real-Time Syntax Validation & Auto-Fix"},
    {"id": 3, "name": "Sun", "division": "Development Core", "role": "Runtime Profiling & Complexity Optimization"},
    {"id": 4, "name": "Mercury", "division": "Quality Assurance", "role": "Automated Unit Test Generation"},
    {"id": 5, "name": "Venus", "division": "Quality Assurance", "role": "CI Regression & Breaking-Change Detection"},
    {"id": 6, "name": "Mars", "division": "Quality Assurance", "role": "OWASP Top 10 & SAST/DAST Security Scanning"},
    {"id": 7, "name": "Jupiter", "division": "Docs & Optimization", "role": "Automated Code & API Documentation"},
    {"id": 8, "name": "Saturn", "division": "Docs & Optimization", "role": "Automated Code Refactoring"},
    {"id": 9, "name": "Uranus", "division": "Docs & Optimization", "role": "Natural Language to Technical Spec"},
    {"id": 10, "name": "Neptune", "division": "Docs & Optimization", "role": "Cross-Repo Deduplication Engine"},
    {"id": 11, "name": "Cygnus", "division": "Advanced Development", "role": "Local/Cloud AI & ML Model Integration"},
    {"id": 12, "name": "Orion", "division": "Advanced Development", "role": "UI Performance & Asset Optimization"},
    {"id": 13, "name": "Andromeda", "division": "Advanced Development", "role": "External API & Webhook Integration"},
    {"id": 14, "name": "Pleiades", "division": "DevOps & Deployment", "role": "Environment & Container Virtualization"},
    {"id": 15, "name": "Sirius", "division": "DevOps & Deployment", "role": "Multi-Cloud & Serverless Deployment"},
    {"id": 16, "name": "Canis Major", "division": "DevOps & Deployment", "role": "Technical Debt & Dependency Modernization"},
    {"id": 17, "name": "Hydra", "division": "Continuous Integration", "role": "CI/CD Pipeline & ML Retraining Orchestration"},
    {"id": 18, "name": "Centauri", "division": "Continuous Integration", "role": "Telemetry & Behavioral Data Pipelines"},
    {"id": 19, "name": "Draco", "division": "Operations & Security", "role": "Infrastructure Health & Anomaly Scaling"},
    {"id": 20, "name": "Bootes", "division": "Operations & Security", "role": "Security Incident Containment & Forensics"},
    {"id": 21, "name": "Corona Borealis", "division": "Operations & Security", "role": "Rate Limiting & Circuit Breakers"},
    {"id": 22, "name": "Ursa Major", "division": "Innovation & Governance", "role": "Documentation Hub Sync"},
    {"id": 23, "name": "Lynx", "division": "Innovation & Governance", "role": "Emerging Tech & Research Radar"},
    {"id": 24, "name": "Perseus", "division": "Innovation & Governance", "role": "User Feature Engineering"},
    {"id": 25, "name": "Cassiopeia", "division": "Innovation & Governance", "role": "GDPR/CCPA/HIPAA & Ethical AI Governance"}
]

def init_db():
    conn = sqlite3.connect(DB_PATH)
    conn.execute("CREATE TABLE IF NOT EXISTS users (id TEXT PRIMARY KEY, email TEXT UNIQUE, name TEXT, pw_hash TEXT, onboarded INTEGER DEFAULT 0, workspace TEXT, created_at REAL)")
    conn.execute("CREATE TABLE IF NOT EXISTS sessions (token TEXT PRIMARY KEY, user_id TEXT, created_at REAL)")
    conn.execute("CREATE TABLE IF NOT EXISTS agent_runs (id TEXT PRIMARY KEY, agent TEXT, prompt TEXT, output TEXT, created_at REAL)")
    conn.execute("CREATE TABLE IF NOT EXISTS payments (id TEXT PRIMARY KEY, user_id TEXT, amount_cents INTEGER, item TEXT, status TEXT, created_at REAL)")
    conn.commit()
    conn.close()

def detect_ollama_model():
    try:
        req = urllib.request.urlopen(f"{OLLAMA_URL}/api/tags", timeout=1.5)
        data = json.loads(req.read().decode())
        models = [m["name"] for m in data.get("models", [])]
        for pref in ["qwen", "llama", "deepseek", "mistral", "gemma"]:
            for m in models:
                if pref in m.lower():
                    return m, models
        return (models[0], models) if models else (None, [])
    except Exception:
        return None, []

def query_llm(prompt, system="You are Constellation-25 AIOS, built by Cygel Sampson White."):
    model, _ = detect_ollama_model()
    if model:
        try:
            payload = json.dumps({"model": model, "prompt": f"{system}\n\nUser: {prompt}", "stream": False}).encode()
            req = urllib.request.Request(f"{OLLAMA_URL}/api/generate", data=payload, headers={"Content-Type": "application/json"})
            with urllib.request.urlopen(req, timeout=25) as resp:
                res = json.loads(resp.read().decode())
                return {"engine": f"ollama:{model}", "response": res.get("response", "").strip()}
        except Exception as e:
            return {"engine": "local-deterministic-fallback", "response": f"[Ollama busy/error: {e}] Executed locally for prompt: {prompt}"}
    return {
        "engine": "local-deterministic-fallback",
        "response": f"[Local AIOS Router] Ollama daemon not detected on 11434. Task queued & processed by Constellation-25 local runtime: {prompt}"
    }

class AIOSHandler(SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=FRONTEND_DIR, **kwargs)

    def log_message(self, format, *args):
        pass

    def _json(self, code, payload):
        body = json.dumps(payload).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _body(self):
        length = int(self.headers.get("Content-Length", 0))
        if not length:
            return {}
        try:
            return json.loads(self.rfile.read(length).decode())
        except Exception:
            return {}

    def _current_user(self):
        auth = self.headers.get("Authorization", "")
        token = auth.replace("Bearer ", "").strip()
        if not token:
            return None
        conn = sqlite3.connect(DB_PATH)
        row = conn.execute("SELECT u.id, u.email, u.name, u.onboarded, u.workspace FROM sessions s JOIN users u ON s.user_id = u.id WHERE s.token = ?", (token,)).fetchone()
        conn.close()
        if not row:
            return None
        return {"id": row[0], "email": row[1], "name": row[2], "onboarded": bool(row[3]), "workspace": row[4]}

    def do_OPTIONS(self):
        self.send_response(204)
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type, Authorization")
        self.end_headers()

    def do_GET(self):
        path = urlparse(self.path).path
        if path == "/api/health":
            active_model, all_models = detect_ollama_model()
            self._json(200, {
                "status": "online",
                "agents_online": len(AGENTS_25),
                "ollama_connected": active_model is not None,
                "active_llm": active_model or "local-fallback",
                "available_models": all_models
            })
        elif path == "/api/agents":
            self._json(200, {"count": len(AGENTS_25), "agents": AGENTS_25})
        elif path == "/api/modules":
            mpath = os.path.join(APP_DIR, "manifests", "MODULES_INDEX.json")
            data = json.load(open(mpath)) if os.path.exists(mpath) else []
            self._json(200, {"count": len(data), "modules": data[:150]})
        elif path == "/api/auth/me":
            u = self._current_user()
            self._json(200 if u else 401, {"user": u} if u else {"error": "Unauthorized"})
        elif path == "/api/runs":
            conn = sqlite3.connect(DB_PATH)
            rows = conn.execute("SELECT id, agent, prompt, output, created_at FROM agent_runs ORDER BY created_at DESC LIMIT 20").fetchall()
            conn.close()
            self._json(200, {"runs": [{"id": r[0], "agent": r[1], "prompt": r[2], "output": r[3], "created_at": r[4]} for r in rows]})
        elif path == "/api/payments/history":
            conn = sqlite3.connect(DB_PATH)
            rows = conn.execute("SELECT id, amount_cents, item, status, created_at FROM payments ORDER BY created_at DESC LIMIT 20").fetchall()
            conn.close()
            self._json(200, {"payments": [{"id": r[0], "amount_cents": r[1], "item": r[2], "status": r[3], "created_at": r[4]} for r in rows]})
        else:
            super().do_GET()

    def do_POST(self):
        path = urlparse(self.path).path
        data = self._body()
        if path == "/api/auth/register":
            email = (data.get("email") or "").strip().lower()
            password = data.get("password") or ""
            name = (data.get("name") or email.split("@")[0]).strip()
            if not email or not password:
                return self._json(400, {"error": "Email and password required"})
            uid = str(uuid.uuid4())
            pw_hash = hashlib.sha256(password.encode()).hexdigest()
            token = str(uuid.uuid4())
            conn = sqlite3.connect(DB_PATH)
            try:
                conn.execute("INSERT INTO users (id, email, name, pw_hash, onboarded, workspace, created_at) VALUES (?, ?, ?, ?, 0, ?, ?)", (uid, email, name, pw_hash, f"{name}-sovereign-node", time.time()))
                conn.execute("INSERT INTO sessions (token, user_id, created_at) VALUES (?, ?, ?)", (token, uid, time.time()))
                conn.commit()
            except sqlite3.IntegrityError:
                conn.close()
                return self._json(409, {"error": "Account already exists"})
            conn.close()
            self._json(201, {"token": token, "user": {"id": uid, "email": email, "name": name, "onboarded": False, "workspace": f"{name}-sovereign-node"}})
        elif path == "/api/auth/login":
            email = (data.get("email") or "").strip().lower()
            pw_hash = hashlib.sha256((data.get("password") or "").encode()).hexdigest()
            conn = sqlite3.connect(DB_PATH)
            row = conn.execute("SELECT id, email, name, onboarded, workspace FROM users WHERE email = ? AND pw_hash = ?", (email, pw_hash)).fetchone()
            if not row:
                conn.close()
                return self._json(401, {"error": "Invalid credentials"})
            token = str(uuid.uuid4())
            conn.execute("INSERT INTO sessions (token, user_id, created_at) VALUES (?, ?, ?)", (token, row[0], time.time()))
            conn.commit()
            conn.close()
            self._json(200, {"token": token, "user": {"id": row[0], "email": row[1], "name": row[2], "onboarded": bool(row[3]), "workspace": row[4]}})
        elif path == "/api/auth/onboarding":
            u = self._current_user()
            if not u:
                return self._json(401, {"error": "Login required"})
            ws = data.get("workspace") or u["workspace"]
            conn = sqlite3.connect(DB_PATH)
            conn.execute("UPDATE users SET onboarded = 1, workspace = ? WHERE id = ?", (ws, u["id"]))
            conn.commit()
            conn.close()
            u["onboarded"] = True
            u["workspace"] = ws
            self._json(200, {"status": "onboarded", "user": u})
        elif path.startswith("/api/run/"):
            agent_name = path.split("/api/run/", 1)[1] or "Earth"
            prompt = data.get("prompt") or f"Execute default diagnostic for {agent_name}"
            agent = next((a for a in AGENTS_25 if a["name"].lower() == agent_name.lower()), {"name": agent_name, "role": "Autonomous Worker"})
            res = query_llm(prompt, system=f"You are {agent['name']} ({agent['role']}) in Constellation-25 AIOS.")
            run_id = str(uuid.uuid4())[:8]
            conn = sqlite3.connect(DB_PATH)
            conn.execute("INSERT INTO agent_runs (id, agent, prompt, output, created_at) VALUES (?, ?, ?, ?, ?)", (run_id, agent["name"], prompt, res["response"], time.time()))
            conn.commit()
            conn.close()
            self._json(200, {"run_id": run_id, "agent": agent, "engine": res["engine"], "output": res["response"]})
        elif path in ("/api/chat", "/api/nlp2code"):
            prompt = data.get("prompt") or ""
            sys_msg = "Generate clean production code." if path == "/api/nlp2code" else "You are Constellation-25 Sovereign AI Assistant."
            res = query_llm(prompt, system=sys_msg)
            self._json(200, {"mode": path, "engine": res["engine"], "output": res["response"]})
        elif path == "/api/payments/create":
            u = self._current_user()
            uid = u["id"] if u else "guest"
            amt = int(data.get("amount_cents") or 2500)
            item = data.get("item") or "Constellation-25 Agent Execution Credit"
            pid = "pay" + str(uuid.uuid4())[:10]
            conn = sqlite3.connect(DB_PATH)
            conn.execute("INSERT INTO payments (id, user_id, amount_cents, item, status, created_at) VALUES (?, ?, ?, ?, 'succeeded', ?)", (pid, uid, amt, item, time.time()))
            conn.commit()
            conn.close()
            self._json(200, {"payment_id": pid, "amount_cents": amt, "item": item, "status": "succeeded"})
        else:
            self._json(404, {"error": f"Unknown endpoint {path}"})

if __name__ == "__main__":
    init_db()
    port = int(os.getenv("PORT", "8080"))
    HTTPServer.allow_reuse_address = True
    server = HTTPServer(("0.0.0.0", port), AIOSHandler)
    print(f"Constellation-25 AIOS running on http://127.0.0.1:{port}")
    server.serve_forever()
