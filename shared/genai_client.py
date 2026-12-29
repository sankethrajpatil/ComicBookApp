"""Google GenAI SDK (Vertex AI / gcloud ADC) wrapper for ComicBookApp."""

from __future__ import annotations

import json
import os
from io import BytesIO
from pathlib import Path
from typing import Any

from PIL import Image

from shared.config import PROJECT_ROOT, load_config


def _load_dotenv() -> None:
    env_path = PROJECT_ROOT / ".env"
    if not env_path.exists():
        return
    for line in env_path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        k, v = line.split("=", 1)
        os.environ.setdefault(k.strip(), v.strip())


def get_genai_client(config: dict[str, Any] | None = None):
    """Create a Google GenAI client using GEMINI_API_KEY if set, else Vertex AI ADC."""
    from google import genai

    _load_dotenv()
    api_key = os.environ.get("GEMINI_API_KEY")
    if api_key:
        return genai.Client(api_key=api_key)

    cfg = config or load_config()
    gcp = cfg.get("gcp", {})
    project = os.environ.get("GOOGLE_CLOUD_PROJECT") or gcp.get("project_id")
    location = os.environ.get("GOOGLE_CLOUD_LOCATION") or gcp.get(
        "location", "us-central1"
    )
    return genai.Client(vertexai=True, project=project, location=location)


def _load_pil_images(image_paths: list[str | Path]) -> list[Image.Image]:
    images: list[Image.Image] = []
    for p in image_paths:
        path = Path(p)
        if path.exists():
            images.append(Image.open(path).convert("RGB"))
    return images


def analyze_reference_images(
    image_paths: list[str | Path],
    prompt: str,
    config: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Extract structured JSON traits from reference images using Gemini multimodal."""
    cfg = config or load_config()
    model = cfg.get("models", {}).get("vision_model", "gemini-2.5-flash")
    client = get_genai_client(cfg)

    contents: list[Any] = [prompt, *_load_pil_images(image_paths)]
    response = client.models.generate_content(
        model=model,
        contents=contents,
        config={"response_mime_type": "application/json"},
    )
    text = (response.text or "{}").strip()
    return json.loads(text)


def generate_image(
    prompt: str,
    output_path: str | Path,
    reference_image_paths: list[str | Path] | None = None,
    aspect_ratio: str | None = None,
    config: dict[str, Any] | None = None,
) -> Path:
    """Generate a character sheet or comic panel image via Vertex AI GenAI SDK.

    When reference_image_paths are supplied, uses Gemini multimodal image generation
    so reference faces, outfits, and styles are conditioned directly.
    """
    from google.genai import types

    cfg = config or load_config()
    models_cfg = cfg.get("models", {})
    image_model = models_cfg.get("image_model", "gemini-2.5-flash-image")
    fallback_model = models_cfg.get("image_fallback_model", "imagen-3.0-generate-002")
    ratio = aspect_ratio or cfg.get("defaults", {}).get("aspect_ratio", "3:4")

    out_path = Path(output_path)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    client = get_genai_client(cfg)

    ref_images = _load_pil_images(reference_image_paths or [])

    if ref_images or image_model.startswith("gemini"):
        contents: list[Any] = [prompt, *ref_images]
        response = client.models.generate_content(
            model=image_model,
            contents=contents,
            config=types.GenerateContentConfig(
                response_modalities=["IMAGE"],
            ),
        )
        for part in response.candidates[0].content.parts:
            if getattr(part, "inline_data", None) and part.inline_data.data:
                img = Image.open(BytesIO(part.inline_data.data))
                img.save(out_path)
                return out_path
        raise RuntimeError(
            f"No image returned by model '{image_model}' for prompt: {prompt[:80]}..."
        )

    result = client.models.generate_images(
        model=fallback_model,
        prompt=prompt,
        config=types.GenerateImagesConfig(
            number_of_images=1,
            aspect_ratio=ratio,
        ),
    )
    generated = result.generated_images[0].image
    generated.save(out_path)
    return out_path
