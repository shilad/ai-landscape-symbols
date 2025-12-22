"""Generate a symbol legend image organized by category."""

import csv
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

from .pipeline import sanitize_filename


def wrap_text(text: str, max_chars: int) -> list[str]:
    """Wrap text to fit within max_chars per line, splitting on word boundaries."""
    words = text.split()
    lines = []
    current_line = ""

    for word in words:
        if not current_line:
            current_line = word
        elif len(current_line) + 1 + len(word) <= max_chars:
            current_line += " " + word
        else:
            lines.append(current_line)
            current_line = word

    if current_line:
        lines.append(current_line)

    return lines


def load_font(size: int) -> ImageFont.FreeTypeFont:
    """Load a font, falling back to default if needed."""
    try:
        return ImageFont.truetype("Arial", size)
    except OSError:
        try:
            return ImageFont.truetype("DejaVuSans", size)
        except OSError:
            return ImageFont.load_default()


def get_size_multiplier(size_name: str) -> float:
    """Get the size multiplier for a plant size category."""
    return {
        "huge": 3.0,
        "large": 2.0,
        "medium": 1.5,
        "small": 1.0,
    }.get(size_name.lower(), 1.0)


def generate_legend(
    csv_path: Path,
    image_dir: Path,
    output_path: Path,
    symbols_per_row: int = 10,
    base_symbol_size: int = 100,
    label_max_chars: int = 18,
) -> None:
    """
    Generate a legend image showing all symbols organized by category.
    Symbol sizes are scaled based on the 'size' column in the CSV.

    Args:
        csv_path: Path to the CSV file with plant data
        image_dir: Path to directory containing symbol images (e.g., output/256x256)
        output_path: Path to save the legend image
        symbols_per_row: Maximum symbols per row (default: 10)
        base_symbol_size: Base size for 'small' plants (default: 100)
        label_max_chars: Max characters per label line (default: 18)
    """
    # Load plants from CSV grouped by category
    plants_by_category: dict[str, list[dict]] = {}
    category_order = []

    with open(csv_path, newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for row in reader:
            category = row.get("category", "other").strip()
            if category not in plants_by_category:
                plants_by_category[category] = []
                category_order.append(category)
            plants_by_category[category].append({
                "name": row.get("name", "").strip(),
                "common_name": row.get("common_name", "").strip(),
                "size": row.get("size", "small").strip(),
            })

    # Layout constants
    padding = 20
    category_header_height = 60
    label_font_size = 18
    label_line_height = 22
    max_label_lines = 3
    label_area_height = label_line_height * max_label_lines + 10
    header_font_size = 36
    max_symbol_size = int(base_symbol_size * 3.0)  # huge size
    cell_padding = 15

    # Load fonts
    header_font = load_font(header_font_size)
    label_font = load_font(label_font_size)

    # Calculate max width based on largest possible row
    max_row_width = padding * 2 + symbols_per_row * (max_symbol_size + cell_padding)

    # First pass: calculate row layouts and total height
    category_layouts = {}
    total_height = padding

    for category in category_order:
        plants = plants_by_category[category]
        rows = []
        current_row = []
        current_row_width = 0

        for plant in plants:
            multiplier = get_size_multiplier(plant["size"])
            symbol_size = int(base_symbol_size * multiplier)
            # Ensure minimum cell width for labels
            min_cell_width = 180
            cell_width = max(symbol_size + cell_padding, min_cell_width)

            if current_row and current_row_width + cell_width > max_row_width - padding * 2:
                rows.append(current_row)
                current_row = []
                current_row_width = 0

            current_row.append({
                **plant,
                "symbol_size": symbol_size,
                "cell_width": cell_width,
            })
            current_row_width += cell_width

        if current_row:
            rows.append(current_row)

        # Calculate height for this category
        category_height = category_header_height
        for row in rows:
            row_height = max(p["symbol_size"] for p in row) + label_area_height + cell_padding
            category_height += row_height

        category_layouts[category] = {"rows": rows, "height": category_height}
        total_height += category_height + padding

    # Create the legend image
    legend = Image.new("RGB", (max_row_width, total_height), (255, 255, 255))
    draw = ImageDraw.Draw(legend)

    y = padding

    for category in category_order:
        layout = category_layouts[category]
        rows = layout["rows"]

        # Draw category header
        header_text = category.upper()
        draw.text((padding, y), header_text, fill=(50, 50, 50), font=header_font)
        y += category_header_height

        # Draw each row
        for row in rows:
            row_height = max(p["symbol_size"] for p in row)
            x = padding

            for plant in row:
                symbol_size = plant["symbol_size"]
                cell_width = plant["cell_width"]

                # Center symbol horizontally within cell and vertically in row
                x_offset = (cell_width - symbol_size) // 2
                y_offset = (row_height - symbol_size) // 2

                # Load and paste symbol
                filename = f"{sanitize_filename(plant['name'])}.png"
                image_path = image_dir / filename

                if image_path.exists():
                    try:
                        symbol = Image.open(image_path)
                        # Resize to target size
                        symbol = symbol.resize((symbol_size, symbol_size), Image.Resampling.LANCZOS)
                        if symbol.mode == "RGBA":
                            # Create white background for transparent images
                            bg = Image.new("RGB", symbol.size, (255, 255, 255))
                            bg.paste(symbol, mask=symbol.split()[3])
                            symbol = bg
                        legend.paste(symbol, (x + x_offset, y + y_offset))
                    except Exception as e:
                        print(f"Error loading {filename}: {e}")
                        draw.rectangle(
                            [x + x_offset, y + y_offset, x + x_offset + symbol_size, y + y_offset + symbol_size],
                            outline=(200, 200, 200),
                            width=2,
                        )
                else:
                    print(f"Missing: {filename}")
                    draw.rectangle(
                        [x + x_offset, y + y_offset, x + x_offset + symbol_size, y + y_offset + symbol_size],
                        outline=(200, 200, 200),
                        width=2,
                    )

                # Draw label (common name, wrapped based on cell width)
                label = plant["common_name"] or plant["name"]
                # Calculate max chars based on cell width (approx 10px per char at font size 18)
                max_chars_for_cell = max(cell_width // 10, 12)
                lines = wrap_text(label, max_chars_for_cell)[:max_label_lines]

                label_y = y + row_height + 5
                for line in lines:
                    # Center the text under the cell
                    bbox = draw.textbbox((0, 0), line, font=label_font)
                    line_width = bbox[2] - bbox[0]
                    line_x = x + (cell_width - line_width) // 2
                    draw.text((line_x, label_y), line, fill=(80, 80, 80), font=label_font)
                    label_y += label_line_height

                x += cell_width

            y += row_height + label_area_height + cell_padding

        y += padding

    # Save the legend
    legend.save(output_path, format="PNG")
    print(f"Legend saved to: {output_path}")


def main() -> int:
    """CLI entry point for legend generation."""
    import argparse
    import sys

    from dotenv import load_dotenv
    load_dotenv()

    parser = argparse.ArgumentParser(
        description="Generate a symbol legend image"
    )
    parser.add_argument(
        "-i", "--input",
        type=Path,
        required=True,
        help="Path to CSV file with plant data",
    )
    parser.add_argument(
        "-d", "--image-dir",
        type=Path,
        required=True,
        help="Directory containing symbol images (e.g., output/256x256)",
    )
    parser.add_argument(
        "-o", "--output",
        type=Path,
        default=Path("legend.png"),
        help="Output path for legend image (default: legend.png)",
    )
    parser.add_argument(
        "--symbols-per-row",
        type=int,
        default=10,
        help="Maximum symbols per row (default: 10)",
    )

    args = parser.parse_args()

    if not args.input.exists():
        print(f"Error: CSV file not found: {args.input}", file=sys.stderr)
        return 1

    if not args.image_dir.exists():
        print(f"Error: Image directory not found: {args.image_dir}", file=sys.stderr)
        return 1

    generate_legend(
        csv_path=args.input,
        image_dir=args.image_dir,
        output_path=args.output,
        symbols_per_row=args.symbols_per_row,
    )

    return 0


if __name__ == "__main__":
    import sys
    sys.exit(main())
