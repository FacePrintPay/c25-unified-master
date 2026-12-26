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

## RPA & Natural Language Programming (NLP) Build Framework

Combines **Natural Language Processing (NLP)** with **Robotic Process Automation (RPA)** orchestration principles (UiPath, Automation Anywhere, Blue Prism patterns executed autonomously via `/api/nlp2code` and the Artifacts Compiler) to turn plain-language instructions into packaged, deployable software:

1. **Instruction Input:** Natural-language specs via UI, CLI, or `/api/nlp2code`.
2. **NLP Analysis:** Extracts functionality, language, dependencies, and runtime constraints.
3. **Code Generation:** Synthesizes clean, modular source code from verified templates and LLM output.
4. **Build & Packaging:** Automates dependency resolution, validation, model serialization, and container bundling.
5. **Deployment:** Pushes verified builds to Termux/Linux runtimes, GitHub repositories, or cloud targets.

### Backend Module Functions (`backend/sentiment_pipeline.py`)

| Function | Purpose |
| :--- | :--- |
| `train_model(texts, labels, model_path, epochs)` | Initializes `blackbox`, compiles a dense neural model (`Adam` + `BinaryCrossentropy`), trains on tokenized sequences, and saves `sentiment_model.h5`. |
| `load_model(model_path)` | Loads the serialized `.h5` model artifact once into memory with exception handling for zero-overhead reuse. |
| `predict_sentiment(text, model)` | Runs single-pass inference (`Positive` / `Negative`) with deterministic fallback if `blackbox` is offline. |
