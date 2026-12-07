"""Command-line chatbot; run with --backend cloud or --backend local."""
import argparse
import os
import time
from dataclasses import dataclass
from pathlib import Path
from prompts import build_system_prompt

@dataclass
class Reply:
    text: str
    model: str
    seconds: float
    input_tokens: int | None = None
    output_tokens: int | None = None

class ChatError(Exception):
    pass

class Chatbot:
    def __init__(self, backend=None, client=None, model=None, sleep=time.sleep):
        from dotenv import load_dotenv
        load_dotenv(Path(__file__).with_name(".env"))
        self.backend = backend or os.getenv("BACKEND", "cloud")
        self.sleep = sleep
        self.system = build_system_prompt()
        self.reset()
        if self.backend == "cloud":
            self.cloud_provider = os.getenv(
                "CLOUD_PROVIDER", "openrouter"
            )

            if self.cloud_provider == "groq":
                self.model = model or os.getenv(
                    "CLOUD_MODEL", "qwen/qwen3.8-27b"
                )
                key = os.getenv("GROQ_API_KEY", "")
                base_url = "https://api.groq.com/openai/v1"

            else:
                self.model = model or os.getenv(
                    "CLOUD_MODEL", "openrouter/free"
                )
                if self.model != "openrouter/free" and not self.model.endswith(":free"):
                    raise ChatError("Paid models are disabled.")

                key = os.getenv("OPENROUTER_API_KEY", "")
                base_url = "https://openrouter.ai/api/v1"

            if client is None:
                from openai import OpenAI

                if not key.strip():
                    raise ChatError("Missing API key in .env")

                client = OpenAI(
                    base_url=base_url,
                    api_key=key,
                    timeout=60,
                    max_retries=0
                )
        elif self.backend == "local":
            self.model = model or os.getenv("LOCAL_MODEL", "qwen3:4b")
            if client is None:
                import ollama
                client = ollama.Client(host="http://localhost:11434", timeout=300)
        else:
            raise ChatError("BACKEND must be cloud or local.")
        self.client = client

    def reset(self):
        # The full conversation is kept in memory, never permanently stored.
        self.history = [{"role": "system", "content": self.system}]

    def ask(self, question):
        # Only commit the turn if the API call succeeds.
        messages = self.history + [{"role": "user", "content": question}]
        started = time.perf_counter()
        for attempt in range(4):
            try:
                if self.backend == "cloud":
                    result = self.client.chat.completions.create(
                        model=self.model, messages=messages,
                        temperature=0.2, max_tokens=700)
                    answer = result.choices[0].message.content or ""
                    model = result.model or self.model
                    usage = result.usage
                    i = usage.prompt_tokens if usage else None
                    o = usage.completion_tokens if usage else None
                else:
                    result = self.client.chat(
                        model=self.model, messages=messages, think=False,
                        options={"temperature": 0.2, "num_predict": 700, "num_ctx": 8192})
                    answer = result.message.content or ""
                    model = result.model or self.model
                    i, o = result.prompt_eval_count, result.eval_count
                if not answer.strip():
                    raise ChatError("The model returned an empty answer. Try a different free model.")
                break
            except ChatError:
                raise
            except Exception as err:
                status = getattr(err, "status_code", None)
                name = type(err).__name__
                if status == 429 or name == "RateLimitError":
                    if attempt == 3:
                        raise ChatError("Rate limit reached after three retries. Check daily quota or try later.") from None
                    delay = 2 ** attempt
                    headers = getattr(getattr(err, "response", None), "headers", {})
                    try:
                        delay = max(delay, float(headers.get("retry-after", 0)))
                    except (ValueError, TypeError):
                        pass
                    if delay > 60:
                        raise ChatError("Rate limit requires a longer wait. Try again later.") from None
                    print(f"Rate limited. Retry {attempt + 1}/3 in {delay:g}s.")
                    self.sleep(delay)
                    continue
                if status == 401 or name == "AuthenticationError":
                    raise ChatError("Invalid API key. Check .env.") from None
                if status == 402:
                    raise ChatError("Credits unavailable. Select a free model; do not buy credits.") from None
                if status == 404:
                    raise ChatError("Model not found. Check model ID or run ollama pull for the local model.") from None
                if self.backend == "local":
                    raise ChatError(f"Local model request failed ({name}). Ensure Ollama is running and the model is downloaded.") from None
                if name in ("APIConnectionError", "APITimeoutError", "ConnectError"):
                    raise ChatError("Network error. Check your internet connection.") from None
                raise ChatError(f"Cloud request failed ({name}, HTTP {status or 'unknown'}).") from None
        self.history = messages + [{"role": "assistant", "content": answer}]
        return Reply(answer, model, time.perf_counter()-started, i, o)

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--backend", choices=["cloud", "local"])
    args = parser.parse_args()
    try:
        bot = Chatbot(args.backend)
    except (ChatError, OSError, ValueError, ImportError) as err:
        print("Setup error:", err)
        return
    print(f"Ask aTeam | {bot.backend}: {bot.model}")
    print("Hello! How can I help you learn about aTeam? Type exit or quit to leave; reset starts a new conversation.")
    while True:
        try:
            question = input("\nYou: ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\nGoodbye!")
            break
        if question.lower() in ("quit", "exit"):
            print("Thank you for chatting with aTeam. Goodbye!")
            break
        if question.lower() == "reset":
            bot.reset()
            print("Conversation cleared.")
            continue
        if not question:
            continue
        try:
            reply = bot.ask(question)
            print("aTeam:", reply.text)
            if bot.backend == "cloud":
                print(f"Tokens: input={reply.input_tokens}, output={reply.output_tokens}; model={reply.model}")
            print(f"Response time: {reply.seconds:.2f}s")
        except ChatError as err:
            print("Error:", err)

if __name__ == "__main__":
    main()
