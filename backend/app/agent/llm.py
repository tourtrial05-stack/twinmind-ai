"""The only file that talks to Gemini."""
import os
import time

from google import genai
from google.genai import errors


class Gemini:
    def __init__(self):
        key = os.getenv("GEMINI_API_KEY")  # loaded from .env by app.db
        if not key:
            raise SystemExit("GEMINI_API_KEY is missing from .env")
        self.client = genai.Client(api_key=key)
        self.model = os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite")

    def _generate(self, **kwargs):
        """Retry when Gemini is overloaded (5xx). Other errors are raised at once."""
        for wait in (2, 5, None):
            try:
                return self.client.models.generate_content(model=self.model, **kwargs)
            except errors.ServerError:
                if wait is None:
                    raise
                time.sleep(wait)

    def parse(self, prompt: str, schema):
        r = self._generate(
            contents=prompt,
            config={"response_mime_type": "application/json", "response_schema": schema})
        return schema.model_validate_json(r.text)

    def write(self, prompt: str) -> str:
        return self._generate(contents=prompt).text or ""
