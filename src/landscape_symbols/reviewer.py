"""Review generated symbols for quality issues."""

import base64
import json
from pathlib import Path

from openai import OpenAI

REVIEW_PROMPT = """Analyze this landscape design symbol image and answer these questions:

1. TOP_VIEW: Is this a top-down/bird's eye view of a plant? (not a side view, not angled)
2. FULL_COLOR: Is this image in full color? (not grayscale, not monochrome, not black and white)
3. SINGLE_LABEL: Looking at the entire image, does the plant label/text appear only ONCE at the bottom? Check if there is any text baked INTO the symbol itself (above the white label area). Text in the symbol area is a failure.

Respond with JSON only:
{
    "top_view": true/false,
    "top_view_reason": "brief explanation",
    "full_color": true/false,
    "full_color_reason": "brief explanation",
    "single_label": true/false,
    "single_label_reason": "brief explanation",
    "passes": true/false
}

"passes" should be true only if ALL THREE criteria are met."""


class SymbolReviewer:
    """Reviews generated symbols for quality issues."""

    def __init__(self, client: OpenAI | None = None, model: str = "gpt-4o"):
        self.client = client or OpenAI()
        self.model = model

    def review_image(self, image_path: Path) -> dict:
        """
        Review a single image for quality issues.

        Returns:
            Dict with top_view, full_color, single_label, passes, and reasons
        """
        # Read and encode the image
        with open(image_path, "rb") as f:
            image_base64 = base64.b64encode(f.read()).decode("utf-8")

        response = self.client.responses.create(
            model=self.model,
            input=[
                {
                    "role": "user",
                    "content": [
                        {
                            "type": "input_image",
                            "image_url": f"data:image/png;base64,{image_base64}",
                        },
                        {
                            "type": "input_text",
                            "text": REVIEW_PROMPT,
                        },
                    ],
                }
            ],
        )

        # Parse JSON response
        response_text = response.output_text.strip()
        # Handle markdown code blocks
        if response_text.startswith("```"):
            lines = response_text.split("\n")
            response_text = "\n".join(lines[1:-1])

        return json.loads(response_text)


def get_plant_files(output_dir: Path) -> dict[str, list[Path]]:
    """
    Get all plant files grouped by plant name.

    Returns:
        Dict mapping plant name (without extension) to list of paths across all sizes
    """
    plants: dict[str, list[Path]] = {}

    for size_dir in output_dir.iterdir():
        if not size_dir.is_dir() or "x" not in size_dir.name:
            continue

        for image_path in size_dir.glob("*.png"):
            plant_name = image_path.stem
            if plant_name not in plants:
                plants[plant_name] = []
            plants[plant_name].append(image_path)

    return plants


def remove_plant_files(files: list[Path]) -> None:
    """Remove all files for a plant."""
    for file_path in files:
        file_path.unlink()
