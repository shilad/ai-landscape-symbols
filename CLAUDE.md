# Landscape Design Symbols Project

## Overview
This project generates transparent landscape architecture symbols for plants using OpenAI's Responses API. It features a self-reflection pipeline that evaluates generated images and retries if they don't meet quality criteria.

## Project Structure
```
src/landscape_symbols/
├── __init__.py      # Package exports
├── main.py          # CLI entry point
├── models.py        # Plant and GenerationResult data classes
├── generator.py     # Image generation via OpenAI Responses API
├── evaluator.py     # Image quality evaluation via GPT vision
└── pipeline.py      # Orchestration with retry logic
```

## Setup
```bash
# Install dependencies (requires Python 3.13+)
pip install -e .

# Option 1: Create a .env file (recommended)
cp .env.example .env
# Edit .env and add your API key

# Option 2: Export directly
export OPENAI_API_KEY="your-key-here"
```

## Usage
```bash
# Generate symbols from a CSV file
landscape-symbols -i plants.csv -o output/

# With custom settings
landscape-symbols -i plants.csv -o output/ --max-attempts 5 --model gpt-4o
```

## CSV Format
```csv
name,common_name,characteristics
Quercus robur,English Oak,Large deciduous tree with lobed leaves
```
Only `name` is required; `common_name` and `characteristics` are optional.

## Key Implementation Details

### OpenAI Responses API
This project uses the new Responses API with the `image_generation` tool:
- Native transparent background support via `background: "transparent"`
- GPT-4o/GPT-5 for both generation and vision-based evaluation
- Base64-encoded PNG output

### Self-Reflection Pipeline
1. Generate symbol with crafted prompt
2. Evaluate using GPT vision (checks: top-down view, landscape style, clean design, plant representation)
3. If evaluation fails, incorporate feedback into retry prompt
4. Maximum 3 attempts by default

### Evaluation Criteria
- Top-down/plan view perspective
- Professional landscape architecture style
- Clean, suitable for technical drawings
- Recognizable plant representation
- All scores ≥ 3 and average ≥ 3.5 to pass

## Development Notes
- The generator uses gpt-4o by default (change with --model flag)
- Failed generations are saved with `_failed.png` suffix
- Progress callbacks available for custom UI integration
