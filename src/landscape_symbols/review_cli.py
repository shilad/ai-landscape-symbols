"""CLI for reviewing generated symbols."""

import argparse
import sys
from pathlib import Path

from dotenv import load_dotenv
from tqdm import tqdm

from .reviewer import SymbolReviewer, get_plant_files, remove_plant_files


def main() -> int:
    """Main entry point for review CLI."""
    load_dotenv()

    parser = argparse.ArgumentParser(
        description="Review generated landscape symbols for quality issues"
    )
    parser.add_argument(
        "-o", "--output",
        type=Path,
        default=Path("output"),
        help="Output directory containing generated images (default: ./output)",
    )
    parser.add_argument(
        "--model",
        type=str,
        default="gpt-4o",
        help="OpenAI model to use for review (default: gpt-4o)",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Show what would be removed without actually removing",
    )

    args = parser.parse_args()

    if not args.output.exists():
        print(f"Error: Output directory not found: {args.output}", file=sys.stderr)
        return 1

    # Get all plants grouped by name
    plants = get_plant_files(args.output)
    if not plants:
        print("No images found to review")
        return 0

    print(f"Found {len(plants)} plants to review")
    if args.dry_run:
        print("DRY RUN - no files will be removed\n")

    reviewer = SymbolReviewer(model=args.model)

    # Review each plant using the largest available image
    failed_plants: list[tuple[str, dict, list[Path]]] = []
    passed_count = 0

    with tqdm(total=len(plants), desc="Reviewing symbols", unit="plant") as pbar:
        for plant_name, files in plants.items():
            # Find the largest image (1024x1024) for review
            largest = max(files, key=lambda p: int(p.parent.name.split("x")[0]))

            try:
                result = reviewer.review_image(largest)

                if result.get("passes", False):
                    passed_count += 1
                    pbar.set_postfix_str(f"✓ {plant_name[:20]}")
                else:
                    failed_plants.append((plant_name, result, files))
                    pbar.set_postfix_str(f"✗ {plant_name[:20]}")

            except Exception as e:
                print(f"\nError reviewing {plant_name}: {e}")
                pbar.set_postfix_str(f"? {plant_name[:20]}")

            pbar.update(1)

    # Summary
    print(f"\n{'='*60}")
    print(f"REVIEW COMPLETE: {passed_count}/{len(plants)} passed")
    print(f"{'='*60}\n")

    if failed_plants:
        print(f"FAILED ({len(failed_plants)} plants):\n")

        for plant_name, result, files in failed_plants:
            print(f"  {plant_name}:")
            if not result.get("top_view", True):
                print(f"    ✗ Top view: {result.get('top_view_reason', 'N/A')}")
            if not result.get("full_color", True):
                print(f"    ✗ Full color: {result.get('full_color_reason', 'N/A')}")
            if not result.get("single_label", True):
                print(f"    ✗ Single label: {result.get('single_label_reason', 'N/A')}")
            print(f"    Files: {len(files)} across all sizes")
            print()

        # Remove failed files
        if not args.dry_run:
            print("Removing failed plant files...")
            for plant_name, _, files in failed_plants:
                remove_plant_files(files)
                print(f"  Removed {len(files)} files for {plant_name}")
            print("\nDone!")
        else:
            print("DRY RUN - no files were removed")
            print("Run without --dry-run to remove failed files")

    return 0 if not failed_plants else 1


if __name__ == "__main__":
    sys.exit(main())
