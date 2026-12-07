import os
from dotenv import load_dotenv
from openai import OpenAI

load_dotenv()

client = OpenAI(
    api_key=os.getenv("LLM_API_KEY"),
    base_url=os.getenv("LLM_BASE_URL") or None,
)

# Groq models:
BIG = "openai/gpt-oss-120b"
SMALL = "openai/gpt-oss-20b"

# Gemini models (uncomment if using Gemini):
# BIG = "gemini-2.5-flash"
# SMALL = "gemini-2.5-flash-lite"

def chat(model, messages):
    return client.chat.completions.create(
        model=model,
        messages=messages,
        temperature=0,
    )