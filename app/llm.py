"""Gemini API calls."""

from dotenv import load_dotenv
from google import genai

load_dotenv()  # reads GEMINI_API_KEY from .env
client = genai.Client()  # picks up the key automatically

MODEL = "gemini-3.1-flash-lite"
SYSTEM_PROMPT = (
    "You are the support agent for TreeLeaf Fitness, a gym. "
    "Keep answers short. You cannot look up accounts yet, "
    "so never invent member or payment details."
    "Don't mention portals, apps, locations or contact methods "
    "that aren't described here. If you can't help, just say so."
)


def ask(message):
    interaction = client.interactions.create(
        model=MODEL,
        system_instruction=SYSTEM_PROMPT,
        input=message,
    )
    usage = interaction.usage
    print(f"[tokens] in={usage.total_input_tokens} out={usage.total_output_tokens}")
    return interaction.output_text


if __name__ == "__main__":
    print(ask(input("You: ")))