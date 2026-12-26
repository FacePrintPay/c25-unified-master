# Constellation-25 AI Operating System (c25-unified-master)
Solely Architected & Built by Cygel Sampson White (#MrGGTP / #AiKi)
A working, full-stack AI Operating System and 25-agent orchestration runtime engineered for Android/Termux (CYGNUS) and Linux/cloud nodes.

## What Is Verified & Working in This Build
1. Unflattened Repository Architecture (backend/): Preserves original directory trees across your core repositories without hash-prefixing filenames.
2. User Authentication & Onboarding (server.py): Full registration (/api/auth/register), login (/api/auth/login), session tokens (/api/auth/me), and workspace onboarding (/api/auth/onboarding) backed by SQLite.
3. 25-Agent Planetary Orchestration (/api/agents, /api/run/<agent>): Live execution across all 25 celestial agents (Earth through Cassiopeia).
4. Local Ollama / Qwen + Cloud AI Inference (/api/chat, /api/nlp2code): Automatically connects to local Ollama (127.0.0.1:11434) with deterministic fallback routing.
5. Biometric / Checkout Ledger (/api/payments/create, /api/payments/history): End-to-end transaction creation and history tracking.

## Run Locally in One Command
```bash
python3 server.py
# Open http://127.0.0.1:8080 in your browser
```
