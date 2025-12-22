"""Image evaluation using OpenAI's Responses API with vision."""

import json
from openai import OpenAI

from .models import Plant


EVALUATION_PROMPT = """You are evaluating a generated landscape architecture symbol for the plant: {plant_name}

Please analyze this image and determine if it meets the following criteria:

1. TOP-DOWN VIEW: Is this a bird's eye / plan view (looking straight down)? NOT a side view or angled view.
2. FULL COLOR: Is this image in FULL COLOR with multiple natural colors? Score 1 if it's black and white, grayscale, or monochrome (single color). Score 5 if it has vibrant, natural plant colors.
3. NO TEXT: Does the image contain ANY text, labels, or captions? Score 5 if there is NO text at all. Score 1 if there is any text visible in the image.
4. LANDSCAPE SYMBOL STYLE: Does it look like a professional landscape architecture symbol?
5. PLANT REPRESENTATION: Does it reasonably represent the specified plant type?
6. USABILITY: Would this work well as a small symbol in a landscape plan?

Respond with a JSON object in this exact format:
{{
    "passed": true or false,
    "scores": {{
        "top_down_view": 1-5,
        "full_color": 1-5,
        "no_text": 1-5,
        "landscape_style": 1-5,
        "plant_representation": 1-5,
        "usability": 1-5
    }},
    "feedback": "Specific feedback for improvement if not passed, or positive notes if passed"
}}

CRITICAL: A symbol FAILS automatically if:
- full_color < 3 (image is grayscale or monochrome)
- no_text < 5 (any text is present in the image)
- top_down_view < 3 (not a proper top-down view)

A symbol passes only if it meets all critical criteria AND all scores are 3+ AND average is 3.5+."""


class SymbolEvaluator:
    """Evaluates landscape symbols using OpenAI's vision capabilities."""

    def __init__(
        self,
        client: OpenAI | None = None,
        model: str = "gpt-5.2",
        pass_threshold: float = 3.5,
    ):
        self.client = client or OpenAI()
        self.model = model
        self.pass_threshold = pass_threshold

    def evaluate(
        self, image_base64: str, plant: Plant
    ) -> tuple[bool, str]:
        """
        Evaluate a generated landscape symbol.

        Args:
            image_base64: Base64-encoded image data
            plant: The plant the symbol represents

        Returns:
            Tuple of (passed: bool, feedback: str)
        """
        prompt = EVALUATION_PROMPT.format(plant_name=plant.display_name)

        response = self.client.responses.create(
            model=self.model,
            input=[{
                "role": "user",
                "content": [
                    {
                        "type": "input_text",
                        "text": prompt,
                    },
                    {
                        "type": "input_image",
                        "image_url": f"data:image/png;base64,{image_base64}",
                    },
                ],
            }],
        )

        # Extract text response
        response_text = ""
        for item in response.output:
            if item.type == "message":
                for content in item.content:
                    if content.type == "output_text":
                        response_text = content.text
                        break

        # Parse JSON response
        try:
            # Try to extract JSON from the response
            json_start = response_text.find("{")
            json_end = response_text.rfind("}") + 1
            if json_start >= 0 and json_end > json_start:
                json_str = response_text[json_start:json_end]
                result = json.loads(json_str)
            else:
                return False, f"Could not parse evaluation response: {response_text}"
        except json.JSONDecodeError:
            return False, f"Invalid JSON in evaluation response: {response_text}"

        passed = result.get("passed", False)
        feedback = result.get("feedback", "No feedback provided")
        scores = result.get("scores", {})

        # Double-check pass criteria with strict enforcement
        if scores:
            score_values = list(scores.values())
            avg_score = sum(score_values) / len(score_values)
            min_score = min(score_values)

            # Critical criteria that cause automatic failure
            critical_failures = []
            if scores.get("full_color", 5) < 3:
                critical_failures.append("Image is grayscale/monochrome - must be full color")
            if scores.get("no_text", 5) < 5:
                critical_failures.append("Image contains text - must have no text")
            if scores.get("top_down_view", 5) < 3:
                critical_failures.append("Not a proper top-down view")

            if critical_failures:
                passed = False
                feedback = f"CRITICAL FAILURES: {'; '.join(critical_failures)}. {feedback}"
            elif min_score < 3 or avg_score < self.pass_threshold:
                passed = False
                feedback = (
                    f"{feedback} (Scores: {scores}, "
                    f"avg={avg_score:.1f}, min={min_score})"
                )

        return passed, feedback
