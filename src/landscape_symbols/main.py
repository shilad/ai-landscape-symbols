"""CLI entry point for landscape symbol generation."""

import argparse
import sys
from pathlib import Path

from dotenv import load_dotenv

from .pipeline import SymbolPipeline, load_plants_from_csv, sanitize_filename, DEFAULT_SIZES


def main() -> int:
    """Main entry point."""
    load_dotenv()  # Load .env file if present

    parser = argparse.ArgumentParser(
        description="Generate landscape design symbols for plants",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Example CSV format:
    name,common_name,characteristics,notes
    Quercus robur,English Oak,Large deciduous tree,Use warm autumn colors
    Acer palmatum,Japanese Maple,Small ornamental tree,Delicate red leaves

Output structure:
    output/1024x1024/plant_name.png
    output/512x512/plant_name.png
    output/256x256/plant_name.png
    output/128x128/plant_name.png

Environment variables:
    OPENAI_API_KEY - Your OpenAI API key (required)
        """,
    )
    parser.add_argument(
        "-i", "--input",
        type=Path,
        required=True,
        help="Path to CSV file with plant names",
    )
    parser.add_argument(
        "-o", "--output",
        type=Path,
        default=Path("output"),
        help="Output directory for generated images (default: ./output)",
    )
    parser.add_argument(
        "-m", "--max-attempts",
        type=int,
        default=3,
        help="Maximum generation attempts per plant (default: 3)",
    )
    parser.add_argument(
        "--model",
        type=str,
        default="gpt-5.2",
        help="OpenAI model to use (default: gpt-5.2)",
    )
    parser.add_argument(
        "--sizes",
        type=str,
        default=",".join(str(s) for s in DEFAULT_SIZES),
        help=f"Comma-separated output sizes (default: {','.join(str(s) for s in DEFAULT_SIZES)})",
    )
    parser.add_argument(
        "-w", "--workers",
        type=int,
        default=5,
        help="Number of parallel workers (default: 5)",
    )
    parser.add_argument(
        "--force",
        action="store_true",
        help="Regenerate all plants, even if output already exists",
    )
    parser.add_argument(
        "--reasoning",
        type=str,
        default="low",
        choices=["low", "medium", "high"],
        help="Reasoning effort level (default: low)",
    )

    args = parser.parse_args()

    # Validate input file
    if not args.input.exists():
        print(f"Error: Input file not found: {args.input}", file=sys.stderr)
        return 1

    # Load plants
    print(f"Loading plants from: {args.input}")
    try:
        plants = load_plants_from_csv(args.input)
    except Exception as e:
        print(f"Error reading CSV: {e}", file=sys.stderr)
        return 1

    if not plants:
        print("Error: No plants found in CSV file", file=sys.stderr)
        return 1

    # Parse sizes
    sizes = [int(s.strip()) for s in args.sizes.split(",")]

    print(f"Found {len(plants)} plants in CSV")

    # Filter to only plants missing outputs (unless --force)
    if not args.force:
        largest_size = max(sizes)
        size_dir = args.output / f"{largest_size}x{largest_size}"

        missing_plants = []
        for plant in plants:
            filename = f"{sanitize_filename(plant.name)}.png"
            if not (size_dir / filename).exists():
                missing_plants.append(plant)

        skipped = len(plants) - len(missing_plants)
        if skipped > 0:
            print(f"Skipping {skipped} plants with existing outputs")
        plants = missing_plants

    if not plants:
        print("All plants already have outputs. Use --force to regenerate.")
        return 0

    print(f"Generating {len(plants)} plants")
    print(f"Output: {args.output} | Sizes: {', '.join(f'{s}' for s in sizes)} | Workers: {args.workers}")
    print()

    # Create pipeline and process
    pipeline = SymbolPipeline(
        model=args.model,
        max_attempts=args.max_attempts,
        output_dir=args.output,
        sizes=sizes,
        max_workers=args.workers,
        reasoning=args.reasoning,
    )

    results = pipeline.process_all(plants)

    # Summary
    successful = sum(1 for r in results if r.success)
    failed = len(results) - successful

    print(f"\nComplete! {successful}/{len(results)} symbols generated successfully")

    if failed > 0:
        print(f"\nFailed plants:")
        for r in results:
            if not r.success:
                print(f"  - {r.plant.display_name}")

    return 0 if failed == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
