"""Structured document extraction powered by `google/langextract`."""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import langextract as lx

from hub.config import get_default_model, require_auth


@dataclass(frozen=True)
class ExtractionPreset:
    """Prompt and few-shot examples for a LangExtract extraction profile."""

    name: str
    prompt_description: str
    examples: list[lx.data.ExampleData]


EXTRACTION_PRESETS: dict[str, ExtractionPreset] = {
    "contract": ExtractionPreset(
        name="contract",
        prompt_description=(
            "Extract contracting parties, effective_date, monetary_value, obligation, "
            "and governing_law in order of appearance using exact text from the source."
        ),
        examples=[
            lx.data.ExampleData(
                text=(
                    "This Master Services Agreement is entered into on January 15, 2026 "
                    "between Acme Corp and Northstar Labs LLC for $120,000 USD. "
                    "Northstar Labs LLC shall deliver monthly security audits, governed by the laws of California."
                ),
                extractions=[
                    lx.data.Extraction(extraction_class="effective_date", extraction_text="January 15, 2026"),
                    lx.data.Extraction(extraction_class="party", extraction_text="Acme Corp"),
                    lx.data.Extraction(extraction_class="party", extraction_text="Northstar Labs LLC"),
                    lx.data.Extraction(extraction_class="monetary_value", extraction_text="$120,000 USD"),
                    lx.data.Extraction(
                        extraction_class="obligation",
                        extraction_text="deliver monthly security audits",
                    ),
                    lx.data.Extraction(extraction_class="governing_law", extraction_text="California"),
                ],
            )
        ],
    ),
    "article": ExtractionPreset(
        name="article",
        prompt_description=(
            "Extract key claims, quantitative metrics, people, organizations, and dates "
            "in order of appearance using exact verbatim spans from the source."
        ),
        examples=[
            lx.data.ExampleData(
                text=(
                    "On March 3, 2026, Dr. Elena Vance of Horizon AI reported a 42% latency "
                    "reduction across 10,000 production requests."
                ),
                extractions=[
                    lx.data.Extraction(extraction_class="date", extraction_text="March 3, 2026"),
                    lx.data.Extraction(extraction_class="person", extraction_text="Dr. Elena Vance"),
                    lx.data.Extraction(extraction_class="organization", extraction_text="Horizon AI"),
                    lx.data.Extraction(extraction_class="metric", extraction_text="42% latency reduction"),
                    lx.data.Extraction(extraction_class="metric", extraction_text="10,000 production requests"),
                ],
            )
        ],
    ),
    "entities": ExtractionPreset(
        name="entities",
        prompt_description=(
            "Extract people, organizations, locations, and dates in order of appearance "
            "using exact source substrings."
        ),
        examples=[
            lx.data.ExampleData(
                text="Sarah Chen, CTO of Acme Corp in Seattle, met John Doe on May 4, 2026.",
                extractions=[
                    lx.data.Extraction(extraction_class="person", extraction_text="Sarah Chen"),
                    lx.data.Extraction(extraction_class="organization", extraction_text="Acme Corp"),
                    lx.data.Extraction(extraction_class="location", extraction_text="Seattle"),
                    lx.data.Extraction(extraction_class="person", extraction_text="John Doe"),
                    lx.data.Extraction(extraction_class="date", extraction_text="May 4, 2026"),
                ],
            )
        ],
    ),
}


def get_preset(name: str) -> ExtractionPreset:
    """Return a validated extraction preset by name."""
    if name not in EXTRACTION_PRESETS:
        valid = ", ".join(sorted(EXTRACTION_PRESETS))
        raise ValueError(f"Unknown extraction preset '{name}'. Choose one of: {valid}")
    return EXTRACTION_PRESETS[name]


def _serialize_extraction(item: Any) -> dict[str, Any]:
    char_interval = getattr(item, "char_interval", None)
    start_char = getattr(item, "start_char", None)
    end_char = getattr(item, "end_char", None)
    if char_interval is not None:
        start_char = getattr(char_interval, "start_pos", start_char)
        end_char = getattr(char_interval, "end_pos", end_char)

    return {
        "class": getattr(item, "extraction_class", ""),
        "text": getattr(item, "extraction_text", ""),
        "start_char": start_char,
        "end_char": end_char,
        "attributes": getattr(item, "attributes", None),
    }


def extract_structured(
    text: str,
    preset: str = "contract",
    model_id: str | None = None,
    output_dir: Path | None = None,
) -> dict[str, Any]:
    """Run LangExtract on raw text using the selected preset and return structured JSON."""
    require_auth()
    profile = get_preset(preset)
    chosen_model = model_id or get_default_model()

    result = lx.extract(
        text_or_documents=text,
        prompt_description=profile.prompt_description,
        examples=profile.examples,
        model_id=chosen_model,
    )

    extractions = [_serialize_extraction(item) for item in getattr(result, "extractions", [])]
    payload: dict[str, Any] = {
        "preset": profile.name,
        "model": chosen_model,
        "count": len(extractions),
        "extractions": extractions,
    }

    if output_dir is not None:
        output_dir.mkdir(parents=True, exist_ok=True)
        json_path = output_dir / f"extract_{profile.name}.json"
        json_path.write_text(json.dumps(payload, indent=2), encoding="utf-8")
        payload["json_path"] = str(json_path)

        if hasattr(lx, "io") and hasattr(lx.io, "save_annotated_documents"):
            jsonl_name = f"extract_{profile.name}.jsonl"
            lx.io.save_annotated_documents([result], output_name=jsonl_name, output_dir=str(output_dir))
            jsonl_path = output_dir / jsonl_name
            payload["jsonl_path"] = str(jsonl_path)
            if hasattr(lx, "visualize") and jsonl_path.exists():
                html_content = lx.visualize(str(jsonl_path))
                html_path = output_dir / f"extract_{profile.name}.html"
                html_text = getattr(html_content, "data", html_content)
                if isinstance(html_text, str):
                    html_path.write_text(html_text, encoding="utf-8")
                    payload["html_path"] = str(html_path)

    return payload
