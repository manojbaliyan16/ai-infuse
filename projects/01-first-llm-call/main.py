import os
from openai import OpenAI
from dotenv import load_dotenv

load_dotenv()

#client = OpenAI()
client=OpenAI(
    api_key=os.getenv("GROQ_API_KEY"),
    base_url="https://api.groq.com/openai/v1"
)

response = client.chat.completions.create(
    model="openai/gpt-oss-120b",
    messages=[
        {"role": "system", "content": "You are a helpful assistant."},
        {"role": "user", "content": "What is the capital of India?"},
        {"role": "assistant", "content": "The capital of India is New Delhi."},
        {"role": "user", "content": "What is the population of India?"}
    ]
)
print(response.choices[0].message.content)
