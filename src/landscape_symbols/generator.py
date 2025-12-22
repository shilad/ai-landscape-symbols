"""Image generation using OpenAI's Responses API."""

import base64
from openai import OpenAI

from .models import Plant


PROMPT_TEMPLATE = """Create a landscape architecture plan symbol for {plant_name}.

CRITICAL REQUIREMENTS:
1. FULL COLOR - Use vibrant, natural colors appropriate for this plant. DO NOT create black and white, grayscale, or monochrome images. Include multiple colors: greens for foliage, appropriate flower colors, etc.
2. NO TEXT - Do not include ANY text, labels, names, or captions anywhere in the image. The symbol should be purely visual with zero text.
3. TOP-DOWN VIEW - Bird's eye view looking straight down at the plant from above.

IMPORTANT: This image will be resized down to as small as 32x32 pixels, so use BOLD, SIMPLE shapes with minimal fine details.

Additional requirements:
- Clean vector-style illustration suitable for architectural drawings
- Show the plant's characteristic shape and foliage pattern as seen from above
- Professional landscape design symbol style
- Simple, recognizable silhouette with bold shapes
- Minimal fine details - the symbol must be recognizable at very small sizes
- Strong contrast and clear outlines
- Symbol only, no borders or frames
{characteristics}
{notes}"""

RETRY_TEMPLATE = """Create a landscape architecture plan symbol for {plant_name}.

CRITICAL REQUIREMENTS:
1. FULL COLOR - Use vibrant, natural colors appropriate for this plant. DO NOT create black and white, grayscale, or monochrome images. Include multiple colors: greens for foliage, appropriate flower colors, etc.
2. NO TEXT - Do not include ANY text, labels, names, or captions anywhere in the image. The symbol should be purely visual with zero text.
3. TOP-DOWN VIEW - Bird's eye view looking straight down at the plant from above.

IMPORTANT: This image will be resized down to as small as 32x32 pixels, so use BOLD, SIMPLE shapes with minimal fine details.

Additional requirements:
- Clean vector-style illustration suitable for architectural drawings
- Show the plant's characteristic shape and foliage pattern as seen from above
- Professional landscape design symbol style
- Simple, recognizable silhouette with bold shapes
- Minimal fine details - the symbol must be recognizable at very small sizes
- Strong contrast and clear outlines
- Symbol only, no borders or frames
{characteristics}
{notes}

Previous attempt feedback - please address these issues:
{feedback}"""


class SymbolGenerator:
    """Generates landscape symbols using OpenAI's Responses API."""

    def __init__(
        self,
        client: OpenAI | None = None,
        model: str = "gpt-5.2",
        size: str = "1024x1024",
        reasoning: str = "low",
    ):
        self.client = client or OpenAI()
        self.model = model
        self.size = size
        self.reasoning = reasoning

    def _build_prompt(self, plant: Plant, feedback: str | None = None) -> str:
        """Build the generation prompt for a plant."""
        characteristics = ""
        if plant.characteristics:
            characteristics = f"\nPlant characteristics: {plant.characteristics}"

        notes = ""
        if plant.notes:
            notes = f"\nAdditional notes: {plant.notes}"

        if feedback:
            return RETRY_TEMPLATE.format(
                plant_name=plant.display_name,
                characteristics=characteristics,
                notes=notes,
                feedback=feedback,
            )
        return PROMPT_TEMPLATE.format(
            plant_name=plant.display_name,
            characteristics=characteristics,
            notes=notes,
        )

    def generate(self, plant: Plant, feedback: str | None = None) -> tuple[bytes, str]:
        """
        Generate a landscape symbol for a plant.

        Args:
            plant: The plant to generate a symbol for
            feedback: Optional feedback from previous attempt to incorporate

        Returns:
            Tuple of (image_bytes, base64_string)

        Raises:
            Exception: If image generation fails
        """
        prompt = self._build_prompt(plant, feedback)

        response = self.client.responses.create(
            model=self.model,
            input=prompt,
            reasoning={"effort": self.reasoning},
            tools=[{
                "type": "image_generation",
                "size": self.size,
                "background": "transparent",
                "quality": "high",
            }],
        )

        # Extract the generated image from the response
        for item in response.output:
            if item.type == "image_generation_call":
                image_base64 = item.result
                image_bytes = base64.b64decode(image_base64)
                return image_bytes, image_base64

        raise RuntimeError("No image was generated in the response")
