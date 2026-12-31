import os
from google import genai
from google.genai import types
import mcp_server


def run_demo(prompt: str) -> str:
    api_key = os.environ.get("GEMINI_API_KEY")
    if not api_key:
        raise RuntimeError("GEMINI_API_KEY is not set in the environment.")

    client = genai.Client(api_key=api_key)
    chat = client.chats.create(
        model="gemini-3.5-flash-lite",
        config=types.GenerateContentConfig(
            system_instruction=(
                "You are an analytics assistant. Always call list_approved_metrics first, "
                "then call query_governed_metric for any metric or breakdown. "
                "Never write raw SQL or guess numbers."
            ),
            tools=[mcp_server.list_approved_metrics, mcp_server.query_governed_metric],
            temperature=0,
        ),
    )
    response = chat.send_message(prompt)
    return response.text


if __name__ == "__main__":
    question = "Compare gross revenue, gross margin percentage, and return rate across product categories and brands."
    print(run_demo(question))
