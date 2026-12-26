"""The only file that talks to Gemini."""
import os

from google import genai


class Gemini:
    def __init__(self):
        key = os.getenv("GEMINI_API_KEY")  # loaded from .env by app.db
        if not key:
            raise SystemExit("GEMINI_API_KEY is missing from .env")
        self.client = genai.Client(api_key=key)
        self.model = os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite")

    def parse(self, prompt: str, schema):
        r = self.client.models.generate_content(
            model=self.model, contents=prompt,
            config={"response_mime_type": "application/json", "response_schema": schema})
        return schema.model_validate_json(r.text)

    def write(self, prompt: str) -> str:
        return self.client.models.generate_content(model=self.model, contents=prompt).text or ""
