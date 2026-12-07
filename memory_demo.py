from openai import OpenAI
from dotenv import load_dotenv
from prompts import build_system_prompt
import os

# Load configuration
load_dotenv()

# Create API client
client = OpenAI(
    base_url="https://openrouter.ai/api/v1",
    api_key=os.getenv("OPENROUTER_API_KEY")
)

# Load system prompt with company knowledge
system_prompt = build_system_prompt()

# Initialise conversation history
history = [
    {
        "role": "system",
        "content": system_prompt
    }
]

print("Welcome to Ask aTeam!")

while True:

    question = input("\nYou: ")

    if question.lower().strip() in ["exit", "quit"]:
        print("Thank you! Goodbye.")
        break

    history.append({
        "role": "user",
        "content": question
    })

    response = client.chat.completions.create(
        model="openrouter/free",
        messages=history,
        temperature=0.2,
        max_tokens=700
    )

    reply = response.choices[0].message.content

    print("aTeam:", reply)

    history.append({
        "role": "assistant",
        "content": reply
    })

    print("Input tokens:", response.usage.prompt_tokens)
    print("Output tokens:", response.usage.completion_tokens)