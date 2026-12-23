
"""Klien LLM dengan dukungan Anthropic, OpenAI, dan Google Gemini."""

import time
import requests

from config import Config


class AIError(RuntimeError):
    def __init__(self, message, status=502):
        super().__init__(message)
        self.status = status


def configured():
    return bool(Config.AI_API_KEY)


# =========================================================
# ANTHROPIC
# =========================================================

def _anthropic(system, messages, max_tokens):
    base = (
        Config.AI_BASE_URL or "https://api.anthropic.com"
    ).rstrip("/")

    response = requests.post(
        f"{base}/v1/messages",
        timeout=Config.AI_TIMEOUT,
        headers={
            "x-api-key": Config.AI_API_KEY,
            "anthropic-version": "2023-06-01",
            "content-type": "application/json",
        },
        json={
            "model": Config.AI_MODEL,
            "max_tokens": max_tokens,
            "system": system,
            "messages": messages,
        },
    )

    response.raise_for_status()

    return "".join(
        item.get("text", "")
        for item in response.json().get("content", [])
        if item.get("type") == "text"
    )


# =========================================================
# OPENAI
# =========================================================

def _openai(system, messages, max_tokens):
    base = (
        Config.AI_BASE_URL or "https://api.openai.com/v1"
    ).rstrip("/")

    response = requests.post(
        f"{base}/chat/completions",
        timeout=Config.AI_TIMEOUT,
        headers={
            "Authorization": f"Bearer {Config.AI_API_KEY}",
            "Content-Type": "application/json",
        },
        json={
            "model": Config.AI_MODEL,
            "max_completion_tokens": max_tokens,
            "messages": [
                {"role": "system", "content": system},
                *messages,
            ],
        },
    )

    response.raise_for_status()

    return (
        response.json()
        .get("choices", [{}])[0]
        .get("message", {})
        .get("content", "")
    )


# =========================================================
# GOOGLE GEMINI
# =========================================================

def _gemini(system, messages, max_tokens):
    base = (
        Config.AI_BASE_URL
        or "https://generativelanguage.googleapis.com/v1beta"
    ).rstrip("/")

    url = f"{base}/models/{Config.AI_MODEL}:generateContent"

    contents = []

    for message in messages:
        role = message.get("role", "user")
        content = message.get("content", "")

        if role == "system":
            continue

        if isinstance(content, list):
            parts = []

            for item in content:
                if isinstance(item, dict) and item.get("type") == "text":
                    parts.append({"text": item.get("text", "")})
                elif isinstance(item, str):
                    parts.append({"text": item})

        else:
            parts = [{"text": str(content)}]

        if not parts:
            continue

        contents.append({
            "role": "model" if role in ("assistant", "model") else "user",
            "parts": parts,
        })

    if not contents:
        contents = [{
            "role": "user",
            "parts": [{"text": "Halo, perkenalkan diri Anda."}],
        }]

    payload = {
        "systemInstruction": {
            "parts": [{
                "text": system or "Anda adalah asisten AI."
            }]
        },
        "contents": contents,
        "generationConfig": {
            "maxOutputTokens": max_tokens,
            "temperature": 0.7,
        },
    }

    response = requests.post(
        url,
        timeout=Config.AI_TIMEOUT,
        headers={
            "Content-Type": "application/json",
            "x-goog-api-key": Config.AI_API_KEY,
        },
        json=payload,
    )

    response.raise_for_status()

    data = response.json()
    candidates = data.get("candidates", [])

    if not candidates:
        feedback = data.get("promptFeedback", {})
        reason = feedback.get("blockReason", "Tidak ada kandidat jawaban")
        raise AIError(f"Gemini tidak menghasilkan jawaban: {reason}")

    parts = (
        candidates[0]
        .get("content", {})
        .get("parts", [])
    )

    return "".join(
        part.get("text", "")
        for part in parts
        if isinstance(part, dict)
    )


# =========================================================
# DAFTAR PROVIDER
# =========================================================

PROVIDERS = {
    "anthropic": _anthropic,
    "openai": _openai,
    "gemini": _gemini,
}


# =========================================================
# FUNGSI UTAMA CHAT AI + AUTO RETRY
# =========================================================

def chat(system, messages, max_tokens=4000):

    if not configured():
        raise AIError(
            "Fitur AI belum aktif. Isi AI_API_KEY pada file .env "
            "lalu jalankan ulang aplikasi.",
            503,
        )

    provider_name = (
        Config.AI_PROVIDER or ""
    ).strip().lower()

    provider = PROVIDERS.get(provider_name)

    if not provider:
        raise AIError(
            "AI_PROVIDER harus 'anthropic', 'openai', atau 'gemini'.",
            500,
        )

    result = None
    last_error = None

    # Maksimal 3 kali percobaan
    for attempt in range(3):

        try:
            result = provider(system, messages, max_tokens)
            break

        except requests.HTTPError as error:
            response = error.response
            status = (
                response.status_code
                if response is not None
                else 502
            )

            # Coba ulang jika server sibuk atau terkena rate limit
            if status in (429, 503) and attempt < 2:
                wait_time = 2 ** (attempt + 1)
                time.sleep(wait_time)
                last_error = error
                continue

            last_error = error
            break

        except requests.RequestException as error:
            last_error = error

            if attempt < 2:
                time.sleep(2 ** (attempt + 1))
                continue

            break

        except AIError:
            raise

        except (KeyError, ValueError, IndexError, TypeError) as error:
            raise AIError(
                f"Format balasan AI tidak dapat dibaca: {error}"
            )

    # Jika semua percobaan gagal
    if last_error is not None:
        if isinstance(last_error, requests.HTTPError):
            response = last_error.response

            status = (
                response.status_code
                if response is not None
                else 502
            )

            try:
                detail = response.json().get(
                    "error", {}
                ).get("message", "")
            except (ValueError, AttributeError):
                detail = (
                    response.text[:500]
                    if response is not None
                    else ""
                )

            raise AIError(
                f"Penyedia AI gagal setelah 3 percobaan "
                f"(HTTP {status}). "
                f"{detail or 'Periksa API key, model, dan kuota.'}",
                status if status in (400, 401, 403, 404, 429) else 502,
            )

        raise AIError(
            f"Penyedia AI tidak dapat dihubungi setelah 3 percobaan: "
            f"{last_error}"
        )

    if not isinstance(result, str) or not result.strip():
        raise AIError("AI mengembalikan jawaban kosong.")

    return result.strip()
