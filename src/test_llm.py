import os
from dotenv import load_dotenv
from google import genai
from google.genai import types

load_dotenv()

client = genai.Client(
    api_key=os.getenv("GEMINI_API_KEY"),
    http_options=types.HttpOptions(timeout=10000),
)

MODEL = "gemini-3.1-flash-lite"

response = client.models.generate_content(
    model=MODEL,
    contents="Say hello in one friendly sentence.",
)
print(response.text)
