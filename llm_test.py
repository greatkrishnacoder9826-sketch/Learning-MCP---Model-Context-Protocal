
import os
from dotenv import load_dotenv
from groq import Groq

load_dotenv()

api_key = os.getenv("GROQ_API_KEY")

if not api_key:
    raise ValueError("GROQ_API_KEY missing. Check your .env file.")

client = Groq(api_key=api_key)

response = client.chat.completions.create(
    model="openai/gpt-oss-120b",
    messages=[
        {
            "role": "system",
            "content": "You are a helpful AI tutor. Explain concepts in simple Hinglish."
        },
        {
            "role": "user",
            "content": "MCP server kya hota hai? Ek simple example do. 200 words mein explain karo."
        }
    ],
)

print(response.choices[0].message.content)
