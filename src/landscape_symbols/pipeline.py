"""Pipeline for generating and evaluating landscape symbols."""

import base64
import csv
import io
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
from typing import Any

from openai import OpenAI
from PIL import Image
from tqdm import tqdm

from .models import Plant, GenerationResult
from .generator import SymbolGenerator
from .evaluator import SymbolEvaluator

DEFAULT_SIZES = [1024, 512, 256, 128, 64, 32]


def load_plants_from_csv(csv_path: Path) -> list[Plant]:
    """
    Load plants from a CSV file.

    Expected CSV format:
        name,common_name,characteristics,notes
        Quercus robur,English Oak,Large deciduous tree with lobed leaves,Use warm autumn colors
        ...

    The 'name' column is required; others are optional.
    """
    plants = []
    with open(csv_path, newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for row in reader:
            name = row.get("name", "").strip()
            if not name:
                continue
            plants.append(
                Plant(
                    name=name,
                    common_name=row.get("common_name", "").strip() or None,
                    characteristics=row.get("characteristics", "").strip() or None,
                    notes=row.get("notes", "").strip() or None,
                )
            )
    return plants


def sanitize_filename(name: str) -> str:
    """Convert a plant name to a safe filename."""
    safe = "".join(c if c.isalnum() or c in " -_" else "_" for c in name)
    return safe.replace(" ", "_").lower()


def resize_image(image_bytes: bytes, size: int) -> Image.Image:
    """Resize an image to the specified square size, preserving transparency."""
    img = Image.open(io.BytesIO(image_bytes))
    if img.mode != "RGBA":
        img = img.convert("RGBA")
    return img.resize((size, size), Image.Resampling.LANCZOS)




def save_image(img: Image.Image, path: Path) -> None:
    """Save a PIL Image to a file."""
    img.save(path, format="PNG")


class SymbolPipeline:
    """Orchestrates symbol generation with evaluation and retry logic."""

    def __init__(
        self,
        client: OpenAI | None = None,
        model: str = "gpt-5.2",
        max_attempts: int = 3,
        output_dir: Path | None = None,
        sizes: list[int] | None = None,
        max_workers: int = 5,
        reasoning: str = "low",
    ):
        self.client = client or OpenAI()
        self.model = model
        self.max_attempts = max_attempts
        self.output_dir = output_dir or Path("output")
        self.sizes = sizes or DEFAULT_SIZES
        self.max_workers = max_workers
        self.reasoning = reasoning

        # Create size subdirectories
        for size in self.sizes:
            size_dir = self.output_dir / f"{size}x{size}"
            size_dir.mkdir(parents=True, exist_ok=True)

        self.generator = SymbolGenerator(client=self.client, model=self.model, reasoning=self.reasoning)
        self.evaluator = SymbolEvaluator(client=self.client, model=self.model)

    def process_plant(
        self,
        plant: Plant,
        on_attempt: Callable[..., Any] | None = None,
    ) -> GenerationResult:
        """
        Generate a symbol for a plant with evaluation and retry.

        Args:
            plant: The plant to generate a symbol for
            on_attempt: Optional callback(attempt, max_attempts, feedback) for progress

        Returns:
            GenerationResult with success status and image data
        """
        result = GenerationResult(plant=plant, success=False)
        feedback = None

        for attempt in range(1, self.max_attempts + 1):
            result.attempts = attempt

            if on_attempt:
                on_attempt(attempt, self.max_attempts, feedback)

            try:
                # Generate the image
                image_bytes, image_base64 = self.generator.generate(
                    plant, feedback=feedback
                )
                result.image_base64 = image_base64

                # Evaluate the result
                passed, eval_feedback = self.evaluator.evaluate(image_base64, plant)
                result.evaluation_feedback.append(eval_feedback)

                if passed:
                    # Save at all sizes
                    filename = f"{sanitize_filename(plant.name)}.png"

                    for size in self.sizes:
                        size_dir = self.output_dir / f"{size}x{size}"
                        symbol = resize_image(image_bytes, size)
                        save_image(symbol, size_dir / filename)

                    # Store path to largest size
                    result.image_path = self.output_dir / f"{self.sizes[0]}x{self.sizes[0]}" / filename
                    result.success = True
                    return result

                # Prepare feedback for retry
                feedback = eval_feedback

            except Exception as e:
                error_msg = f"Generation error: {e}"
                result.evaluation_feedback.append(error_msg)
                feedback = error_msg

        # Max attempts reached - save the last attempt anyway at all sizes
        if result.image_base64:
            image_bytes = base64.b64decode(result.image_base64)
            filename = f"{sanitize_filename(plant.name)}_failed.png"

            for size in self.sizes:
                size_dir = self.output_dir / f"{size}x{size}"
                resized = resize_image(image_bytes, size)
                save_image(resized, size_dir / filename)

            result.image_path = self.output_dir / f"{self.sizes[0]}x{self.sizes[0]}" / filename

        return result

    def process_all(self, plants: list[Plant]) -> list[GenerationResult]:
        """
        Process all plants in parallel with progress bar.

        Args:
            plants: List of plants to process

        Returns:
            List of GenerationResults in original order
        """
        results: dict[int, GenerationResult] = {}

        with ThreadPoolExecutor(max_workers=self.max_workers) as executor:
            # Submit all tasks
            future_to_index = {
                executor.submit(self.process_plant, plant): i
                for i, plant in enumerate(plants)
            }

            # Process completions with progress bar
            with tqdm(total=len(plants), desc="Generating symbols", unit="plant") as pbar:
                for future in as_completed(future_to_index):
                    index = future_to_index[future]
                    plant = plants[index]
                    try:
                        result = future.result()
                        results[index] = result
                        status = "✓" if result.success else "✗"
                        pbar.set_postfix_str(f"{status} {plant.display_name[:20]}")
                    except Exception as e:
                        # Create failed result for exceptions
                        results[index] = GenerationResult(
                            plant=plant,
                            success=False,
                            evaluation_feedback=[str(e)],
                        )
                        pbar.set_postfix_str(f"✗ {plant.display_name[:20]}")
                    pbar.update(1)

        # Return results in original order
        return [results[i] for i in range(len(plants))]
