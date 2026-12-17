
import httpx

OLLAMA_URL = "http://127.0.0.1:11434/api/generate"
MODEL_NAME = "qwen3:1.7b"


async def generate_ai_response(prompt: str):

    timeout = httpx.Timeout(
        300.0,
        connect=10.0
    )

    async with httpx.AsyncClient(timeout=timeout) as client:

        response = await client.post(
            OLLAMA_URL,
            json={
                "model": MODEL_NAME,
                "prompt": prompt,
                "stream": False,
                "think": False,
                "keep_alive": "10m",
                "options": {
                    "num_predict": 1200,
                    "num_ctx": 4096,
                    "temperature": 0.2
                }
            }
        )

        response.raise_for_status()

        result = response.json()

        generated_text = result.get("response", "").strip()

        if not generated_text:
            raise ValueError(
                "Ollama returned an empty response."
            )

        return generated_text