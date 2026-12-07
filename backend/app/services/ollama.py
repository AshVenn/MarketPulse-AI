import asyncio

import httpx


class OllamaUnavailable(RuntimeError):
    pass


class OllamaClient:
    """Local HTTP client with a concurrency limit for model requests."""

    def __init__(self, http, settings):
        self.http = http
        self.settings = settings
        self.slots = asyncio.Semaphore(settings.ollama_concurrency)

    async def request(self, method, path, **options):
        try:
            response = await self.http.request(method, path, **options)
            response.raise_for_status()
            data = response.json()
        except httpx.TimeoutException as exc:
            raise OllamaUnavailable("Ollama request timed out") from exc
        except httpx.HTTPStatusError as exc:
            raise OllamaUnavailable(f"Ollama returned HTTP {exc.response.status_code}") from exc
        except httpx.RequestError as exc:
            raise OllamaUnavailable("Could not connect to local Ollama") from exc
        except ValueError as exc:
            raise OllamaUnavailable("Ollama returned invalid response JSON") from exc
        if not isinstance(data, dict):
            raise OllamaUnavailable("Ollama returned an unexpected response")
        return data

    async def model_identity(self):
        name = self.settings.ollama_model
        models = (await self.request("GET", "/api/tags")).get("models")
        if not isinstance(models, list):
            raise OllamaUnavailable("Could not read local Ollama model inventory")
        for model in models:
            if not isinstance(model, dict) or name != model.get("name"):
                continue
            digest = model.get("digest")
            if (not isinstance(digest, str) or not digest or "cloud" in name.lower()
                    or model.get("remote_host") or model.get("remote_model")):
                break
            version = (await self.request("GET", "/api/version")).get("version")
            return {"name": name, "digest": digest, "size": model.get("size"),
                    "details": model.get("details"), "ollama_version": version}
        raise OllamaUnavailable(f"Local Ollama model is unavailable: {name}")

    async def chat(self, messages, output_format):
        settings = self.settings
        payload = {
            "model": settings.ollama_model, "messages": messages, "format": output_format,
            "stream": False, "think": False,
            "options": {"temperature": settings.ollama_temperature, "num_ctx": settings.ollama_num_ctx,
                        "num_predict": settings.ollama_num_predict},
        }
        async with self.slots:
            return await self.request("POST", "/api/chat", json=payload)


def inference_metrics(response):
    metrics = {}
    for key in ("total_duration", "load_duration", "prompt_eval_duration", "eval_duration"):
        value = response.get(key)
        if type(value) is int and value >= 0:
            metrics[key + "_ms"] = value / 1_000_000
    for key in ("prompt_eval_count", "prompt_eval_cached_count", "eval_count"):
        value = response.get(key)
        if type(value) is int and value >= 0:
            metrics[key] = value
    if metrics.get("eval_duration_ms") and "eval_count" in metrics:
        metrics["generation_tokens_per_second"] = 1000 * metrics["eval_count"] / metrics["eval_duration_ms"]
    return metrics
