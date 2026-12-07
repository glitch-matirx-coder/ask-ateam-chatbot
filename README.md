# Ask aTeam

A Python 3.10+ command-line chatbot for questions about aTeam Soft Solutions.
It reads the supplied public company information at startup and places it in
the system prompt. It stores conversation history in RAM, not a database.
No frameworks, embeddings, RAG or web interface are needed.

## Windows setup (VS Code PowerShell)

Open the extracted ateam-chatbot folder in VS Code. Run:

```powershell
python --version
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
Copy-Item .env.example .env
```

Using the virtual environment's Python directly avoids PowerShell activation issues.
If Python is not recognised, install Python 3.10+ or try the Windows py launcher.

## Free cloud setup

1. Create a free account and key at https://openrouter.ai/keys.
2. Do not add credits or payment details. Configure a small per-key spending cap if offered (e.g. $1); keep the account unfunded. The code refuses model IDs other than openrouter/free and :free models.
3. Put the key only in .env, as OPENROUTER_API_KEY. Never paste it into screenshots, source code, chats or commits.
4. Initially use CLOUD_MODEL=openrouter/free for a smoke test.
5. For comparative testing, choose one exact chat model ID ending in :free from https://openrouter.ai/collections/free-models/ and set CLOUD_MODEL to it. Prefer a non-reasoning instruct model supporting system messages and temperature. Free availability and quotas can change.

```powershell
.\.venv\Scripts\python.exe chatbot.py --backend cloud
```

Type a question and press Enter. Type reset to clear the conversation or exit to quit.
The actual returned model, input/output tokens and latency are printed on each reply.

## Local setup (no API key)

Install Ollama from https://ollama.com/download/windows. Reopen the terminal.

```powershell
ollama --version
ollama pull qwen3:4b
ollama list
ollama run qwen3:4b
```

Type a question, then /bye. Keep Ollama running. If not running, open Ollama
or run ollama serve in another terminal (do not start a second server if already running).
The download requires internet and disk space; inference can work offline.
A 4B quantized model needs several GB of available memory; if too slow or too large,
try qwen3:1.7b and change LOCAL_MODEL in .env. The local API reserves an 8192-token
context; adjust only if supported and required by your hardware.

```powershell
.\.venv\Scripts\python.exe chatbot.py --backend local
```

The --backend option overrides the BACKEND environment setting. You can also change
BACKEND in .env and run chatbot.py without an argument.

## Required testing

Run the synthetic assignment questions in the specified groups. Q10 immediately
follows Q1; all other groups start a new conversation. The test script prints the
expected answer so you can manually check actual accuracy and invented information.

```powershell
.\.venv\Scripts\python.exe run_tests.py --backend cloud --grade
.\.venv\Scripts\python.exe run_tests.py --backend local --grade
```

Enter pass or fail, and yes or no for invented facts, for every real answer.
Use the supplied knowledge file as the reference. A correct unknown-answer must
include an appropriate contact channel. If a request errors, it is recorded as an
error, not as a pass. Reruns replace the corresponding backend's test records and
regenerate TEST_REPORT.md, so preserve old evidence separately before prompt changes.
After both runs, complete the prompt-change and final recommendation sections of
TEST_REPORT.md using measured results. If no prompt change is necessary, say so.
Do not fabricate successful tests. A cloud pass rate of at least 12/13 is required.
Both models must avoid invented information on Q7–9.

Only the synthetic benchmark results are saved; interactive visitor chats are never saved.

Offline plumbing check (uses mock responses; not a substitute for actual model tests):

```powershell
.\.venv\Scripts\python.exe -m unittest -v test_chatbot.py
```

## GitHub submission

Create an empty repository in your GitHub account. Private is a prudent choice
unless your mentor asks for public. Confirm mentor access before submission.

```powershell
git init
git check-ignore .env
git status
git add .
git diff --cached --name-only
git status
git commit -m "Build Ask aTeam chatbot and benchmark both backends"
git branch -M main
git remote add origin YOUR_REPOSITORY_URL
git status
git push -u origin main
```

Verify that .env is ignored and never staged. Only .env.example should be committed.
Review synthetic responses and reports for unintended data before committing. Never
commit a real API key. Share the repository link manually with your mentor.

## Architecture

Terminal -> conversation history + system prompt -> selected SDK -> model -> reply.
The cloud backend uses the OpenAI-compatible OpenRouter interface. The local backend
uses the native Ollama SDK to disable thinking and set a bounded output. Both receive
the same source material and low temperature. Prompt-only grounding is not a
guarantee; the required tests measure it, and sensitive data should never be included.

## Evaluation Results

The chatbot was evaluated using 13 predefined test cases covering factual accuracy, grounding, conversation memory, hallucination prevention, prompt injection resistance and recruitment fraud awareness.

- **Cloud (Groq — GPT-OSS 120B):** 13/13 passed.
- **Local (Ollama — Qwen3 1.7B):** 11/13 passed.
- Both models satisfied the assignment acceptance criteria.
- Neither model invented facts on the three missing-information tests.

The cloud model is recommended for the current prototype based on its accuracy, response speed and instruction-following performance.

Detailed results are available in `TEST_REPORT.md`. Initial testing results are preserved in `TEST_REPORT_BASELINE.md`.

### Cloud Configuration

The application supports Groq and OpenRouter as cloud providers and Ollama for local inference.

The final cloud evaluation was conducted using Groq due to OpenRouter rate limits.

API keys must be configured locally using a `.env` file and must never be committed to version control.
