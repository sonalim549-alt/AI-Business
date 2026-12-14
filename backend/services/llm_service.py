"""Unified LLM service supporting Gemini, OpenAI, and deterministic local fallback."""

from __future__ import annotations

import json
import re
from typing import Any, Callable, TypeVar

from pydantic import BaseModel, ValidationError

from backend.config import get_settings
from backend.logging_config import logger

TModel = TypeVar("TModel", bound=BaseModel)

# Runtime Demo Mode toggle (can be flipped from the Streamlit sidebar without restarting)
_RUNTIME_DEMO_MODE: bool | None = None


def is_demo_mode() -> bool:
    if _RUNTIME_DEMO_MODE is not None:
        return _RUNTIME_DEMO_MODE
    return bool(get_settings().demo_send_mode)


def set_demo_mode(enabled: bool) -> bool:
    global _RUNTIME_DEMO_MODE
    _RUNTIME_DEMO_MODE = bool(enabled)
    logger.info("Runtime Demo Mode set to: %s", _RUNTIME_DEMO_MODE)
    return _RUNTIME_DEMO_MODE

INDIAN_CITIES = [
    "Bengaluru", "Bangalore", "Pune", "Noida", "Gurugram", "Gurgaon", "Hyderabad",
    "Jaipur", "Ahmedabad", "Thane", "Mumbai", "Delhi", "Delhi NCR", "Indore",
    "Lucknow", "Kota", "Patna", "Chandigarh", "Bhopal", "Chennai", "Kolkata",
    "Kanpur", "Surat", "Nagpur", "Kochi",
]

COACHING_KEYWORDS = [
    "jee", "neet", "upsc", "cat", "ielts", "coaching", "batch", "admission",
    "class 10", "class 11", "class 12", "cbse", "icse", "scholarship", "tuition",
    "exam", "syllabus", "demo class", "cuet", "ssc", "foundation", "dropper",
    "student", "fees", "fee", "institute",
]

REAL_ESTATE_KEYWORDS = [
    "bhk", "flat", "apartment", "villa", "plot", "rera", "site visit", "possession",
    "property", "carpet area", "builder", "society", "shop", "commercial",
    "home loan", "rent", "brochure", "floor plan", "real estate", "house",
]


def _has_real_key(key: str) -> bool:
    return bool(key and key.strip() and not key.strip().lower().startswith("your_"))


def get_active_provider() -> str:
    if is_demo_mode():
        return "demo_fallback"
    settings = get_settings()
    provider = settings.llm_provider.strip().lower()
    if provider == "gemini" and _has_real_key(settings.gemini_api_key):
        return "gemini"
    if provider == "openai" and _has_real_key(settings.openai_api_key):
        return "openai"
    # Auto-detect if user put either key in .env
    if _has_real_key(settings.gemini_api_key):
        return "gemini"
    if _has_real_key(settings.openai_api_key):
        return "openai"
    return "fallback"


def _strip_json_fences(raw_text: str) -> str:
    text = raw_text.strip()
    if text.startswith("```"):
        text = re.sub(r"^```(?:json)?\s*", "", text, flags=re.IGNORECASE)
        text = re.sub(r"\s*```$", "", text)
    return text.strip()


def generate_json(
    prompt: str,
    system_prompt: str,
    fallback_fn: Callable[[], dict[str, Any]],
) -> tuple[dict[str, Any], str]:
    """Generate structured JSON via Gemini/OpenAI, falling back safely if unavailable."""
    settings = get_settings()
    provider = get_active_provider()

    if provider == "gemini":
        try:
            from google import genai
            from google.genai import types

            client = genai.Client(api_key=settings.gemini_api_key)
            response = client.models.generate_content(
                model=settings.gemini_model,
                contents=prompt,
                config=types.GenerateContentConfig(
                    system_instruction=system_prompt,
                    response_mime_type="application/json",
                    temperature=0.2,
                ),
            )
            parsed = json.loads(_strip_json_fences(response.text or "{}"))
            return parsed, f"gemini ({settings.gemini_model})"
        except Exception:
            pass

    if provider == "openai":
        try:
            from openai import OpenAI

            client = OpenAI(api_key=settings.openai_api_key)
            response = client.chat.completions.create(
                model=settings.openai_model,
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": prompt},
                ],
                response_format={"type": "json_object"},
                temperature=0.2,
            )
            content = response.choices[0].message.content or "{}"
            parsed = json.loads(_strip_json_fences(content))
            return parsed, f"openai ({settings.openai_model})"
        except Exception:
            pass

    return fallback_fn(), "heuristic_fallback"


def generate_validated_json(
    prompt: str,
    system_prompt: str,
    schema_model: type[TModel],
    fallback_fn: Callable[[], dict[str, Any]],
    max_retries: int = 2,
) -> tuple[dict[str, Any], str]:
    """Generate structured JSON validated against a Pydantic schema, retrying on failure."""
    settings = get_settings()
    provider = get_active_provider()

    if provider in ("gemini", "openai"):
        current_prompt = prompt
        for attempt in range(max_retries + 1):
            raw_text = ""
            mode_label = ""
            try:
                if provider == "gemini":
                    from google import genai
                    from google.genai import types

                    client = genai.Client(api_key=settings.gemini_api_key)
                    response = client.models.generate_content(
                        model=settings.gemini_model,
                        contents=current_prompt,
                        config=types.GenerateContentConfig(
                            system_instruction=system_prompt,
                            response_mime_type="application/json",
                            temperature=0.35,
                        ),
                    )
                    raw_text = response.text or "{}"
                    mode_label = f"gemini ({settings.gemini_model})"
                else:
                    from openai import OpenAI

                    client = OpenAI(api_key=settings.openai_api_key)
                    response = client.chat.completions.create(
                        model=settings.openai_model,
                        messages=[
                            {"role": "system", "content": system_prompt},
                            {"role": "user", "content": current_prompt},
                        ],
                        response_format={"type": "json_object"},
                        temperature=0.35,
                    )
                    raw_text = response.choices[0].message.content or "{}"
                    mode_label = f"openai ({settings.openai_model})"

                parsed = json.loads(_strip_json_fences(raw_text))
                validated = schema_model.model_validate(parsed)
                return validated.model_dump(), mode_label
            except (json.JSONDecodeError, ValidationError) as err:
                if attempt < max_retries:
                    current_prompt = (
                        f"{prompt}\n\nIMPORTANT: Your previous JSON failed schema validation:\n{err}\n"
                        "Return ONLY valid JSON strictly matching every required field and type."
                    )
                    continue
            except Exception:
                break

    fallback_validated = schema_model.model_validate(fallback_fn())
    return fallback_validated.model_dump(), "fallback_sample"


def generate_text(
    prompt: str,
    system_prompt: str,
    fallback_fn: Callable[[], str],
) -> tuple[str, str]:
    """Generate text via Gemini/OpenAI, falling back safely if unavailable."""
    settings = get_settings()
    provider = get_active_provider()

    if provider == "gemini":
        try:
            from google import genai
            from google.genai import types

            client = genai.Client(api_key=settings.gemini_api_key)
            response = client.models.generate_content(
                model=settings.gemini_model,
                contents=prompt,
                config=types.GenerateContentConfig(
                    system_instruction=system_prompt,
                    temperature=0.5,
                ),
            )
            if response.text:
                return response.text.strip(), f"gemini ({settings.gemini_model})"
        except Exception:
            pass

    if provider == "openai":
        try:
            from openai import OpenAI

            client = OpenAI(api_key=settings.openai_api_key)
            response = client.chat.completions.create(
                model=settings.openai_model,
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": prompt},
                ],
                temperature=0.5,
            )
            content = response.choices[0].message.content
            if content:
                return content.strip(), f"openai ({settings.openai_model})"
        except Exception:
            pass

    return fallback_fn(), "heuristic_fallback"


def _parse_indian_budget(text: str) -> float:
    lower = text.lower().replace(",", "")
    patterns = [
        (r"(?:₹|rs\.?|inr)?\s*(\d+(?:\.\d+)?)\s*(?:cr|crore|crores)\b", 1_00_00_000),
        (r"(?:₹|rs\.?|inr)?\s*(\d+(?:\.\d+)?)\s*(?:l|lac|lacs|lakh|lakhs)\b", 1_00_000),
        (r"(?:₹|rs\.?|inr)?\s*(\d+(?:\.\d+)?)\s*(?:k|thousand)\b", 1_000),
        (r"(?:₹|rs\.?|inr)\s*(\d+(?:\.\d+)?)", 1),
        (r"budget[^0-9]{0,20}(\d{4,9})", 1),
    ]
    for pattern, multiplier in patterns:
        match = re.search(pattern, lower)
        if match:
            try:
                return float(match.group(1)) * multiplier
            except ValueError:
                continue
    return 0.0


def _heuristic_extract_lead(raw_message: str, default_source: str = "WhatsApp") -> dict[str, Any]:
    text = raw_message.strip()
    lower = text.lower()

    # 1. Email
    email_match = re.search(r"[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}", text)
    email = email_match.group(0) if email_match else None

    # 2. Phone (Indian mobile format)
    phone_match = re.search(r"(?:\+91[\s-]?)?([6-9]\d{4}[\s-]?\d{5})\b", text)
    phone = None
    if phone_match:
        digits = re.sub(r"\D", "", phone_match.group(1))
        if len(digits) == 10:
            phone = f"+91 {digits[:5]}-{digits[5:]}"

    # 3. Name extraction
    name = "Inbound Prospect"
    name_patterns = [
        r"(?:my name is|this is|i am|i'm|regards[,\s]+|thanks[,\s]+|from[:\s]+)\s*([A-Z][a-z]+(?:\s+[A-Z][a-z]+)?)",
        r"^([A-Z][a-z]+\s+[A-Z][a-z]+)\s*(?:here|:|-)",
    ]
    for pat in name_patterns:
        m = re.search(pat, text, flags=re.MULTILINE)
        if m:
            candidate = m.group(1).strip()
            if candidate.lower() not in ("looking", "interested", "calling", "messaging", "need"):
                name = candidate
                break
    if name == "Inbound Prospect" and email:
        local = re.split(r"[._\d]+", email.split("@")[0])
        parts = [p.capitalize() for p in local if len(p) >= 2][:2]
        if parts:
            name = " ".join(parts)

    # 4. City
    city = None
    for c in INDIAN_CITIES:
        if re.search(rf"\b{re.escape(c.lower())}\b", lower):
            city = "Bengaluru" if c == "Bangalore" else ("Gurugram" if c == "Gurgaon" else c)
            break

    # 5. Vertical detection
    re_hits = sum(1 for kw in REAL_ESTATE_KEYWORDS if kw in lower)
    co_hits = sum(1 for kw in COACHING_KEYWORDS if kw in lower)
    vertical = "Coaching Institute" if co_hits > re_hits else "Real Estate"

    # 6. Budget
    budget = _parse_indian_budget(text)

    # 7. Urgency
    high_terms = ["urgent", "urgently", "immediately", "asap", "this weekend", "tomorrow", "this week", "ready to book", "starting this batch", "pre-approved"]
    low_terms = ["just checking", "not in a hurry", "later this year", "next year", "just browsing", "comparing", "next session"]
    if any(t in lower for t in high_terms):
        urgency = "High"
    elif any(t in lower for t in low_terms):
        urgency = "Low"
    else:
        urgency = "Medium"

    # 8. Need summary
    need = ""
    need_patterns = [
        r"(?:looking for|interested in|need|want to join|enquiring about|admission for)\s+([^.!?\n]{8,110})",
    ]
    for pat in need_patterns:
        m = re.search(pat, text, flags=re.IGNORECASE)
        if m:
            need = m.group(1).strip(" ,.-")
            break
    if not need:
        first_sentence = re.split(r"[.!?\n]", text)[0].strip()
        need = first_sentence[:110] if first_sentence else "General inquiry"

    return {
        "name": name,
        "phone": phone,
        "email": email,
        "budget": budget,
        "need": need,
        "urgency": urgency,
        "city": city,
        "business_vertical": vertical,
        "source": default_source,
    }


def extract_lead_from_message(
    raw_message: str,
    default_source: str = "WhatsApp",
) -> tuple[dict[str, Any], str]:
    """Extract structured lead fields from a raw WhatsApp/email inquiry."""
    system_prompt = (
        "You are an expert CRM data extractor for Indian small businesses "
        "(Real Estate & Coaching Institutes). Extract lead details strictly as JSON with keys: "
        "name (string), phone (string or null, format '+91 XXXXX-XXXXX' if Indian mobile found), "
        "email (string or null), budget (number in INR, e.g. '85 lakhs' -> 8500000, '1.2 lakh' -> 120000, 0 if unknown), "
        "need (concise string describing what they want), "
        "urgency (one of 'High', 'Medium', 'Low'), "
        "city (string or null), "
        "business_vertical (one of 'Real Estate', 'Coaching Institute')."
    )
    prompt = f"Extract lead details from this customer message:\n\n\"\"\"\n{raw_message}\n\"\"\""

    data, mode = generate_json(
        prompt=prompt,
        system_prompt=system_prompt,
        fallback_fn=lambda: _heuristic_extract_lead(raw_message, default_source),
    )

    # Normalize & sanitize LLM output so downstream code never breaks
    fallback = _heuristic_extract_lead(raw_message, default_source)
    urgency = str(data.get("urgency", fallback["urgency"])).strip().title()
    if urgency not in ("High", "Medium", "Low"):
        urgency = fallback["urgency"]

    vertical = str(data.get("business_vertical", fallback["business_vertical"])).strip()
    if vertical not in ("Real Estate", "Coaching Institute"):
        vertical = fallback["business_vertical"]

    try:
        budget_val = float(data.get("budget") or 0)
    except (TypeError, ValueError):
        budget_val = fallback["budget"]
    if budget_val <= 0 and fallback["budget"] > 0:
        budget_val = fallback["budget"]

    normalized = {
        "name": str(data.get("name") or fallback["name"]).strip() or "Inbound Prospect",
        "phone": (str(data.get("phone")).strip() if data.get("phone") else fallback["phone"]),
        "email": (str(data.get("email")).strip().lower() if data.get("email") else fallback["email"]),
        "budget": budget_val,
        "need": str(data.get("need") or fallback["need"]).strip(),
        "urgency": urgency,
        "city": (str(data.get("city")).strip() if data.get("city") else fallback["city"]),
        "business_vertical": vertical,
        "source": default_source,
    }
    return normalized, mode
