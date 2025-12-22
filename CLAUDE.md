# Landscape Design Symbols Project

## Overview
Generates transparent landscape architecture symbols for plants using OpenAI's Responses API (gpt-5.2). Features a self-reflection pipeline that evaluates generated images and retries if they don't meet quality criteria.

## Project Structure
```
src/landscape_symbols/
├── __init__.py      # Package exports
├── main.py          # CLI entry point for symbol generation
├── models.py        # Plant and GenerationResult data classes
├── generator.py     # Image generation via OpenAI Responses API
├── evaluator.py     # Image quality evaluation via GPT vision
├── pipeline.py      # Orchestration with retry logic
├── legend.py        # Legend image generator
└── reviewer.py      # Quality review functions
```

## CLI Commands
- `landscape-symbols`: Generate symbols from CSV
- `landscape-legend`: Create symbol legend image organized by category

## CSV Format
```csv
name,common_name,characteristics,notes,size,category
Acer palmatum,Japanese Maple,Cascading foliage,Weeping form,large,tree
```

Columns:
- `name` (required): Scientific name
- `common_name`: Display name for labels
- `characteristics`: Plant features for prompt
- `notes`: Additional generation instructions
- `size`: huge/large/medium/small (affects legend sizing, 3x/2x/1.5x/1x)
- `category`: tree/shrub/flower/bulb/foliage/grass/groundcover

## Key Parameters
- `--model`: OpenAI model (default: gpt-5.2)
- `--reasoning`: Reasoning effort level (low/medium/high, default: low)
- `--max-attempts`: Retry attempts per plant (default: 3)
- `--workers`: Parallel workers (default: 5)
- `--sizes`: Output sizes (default: 1024,512,256,128,64,32)

## Evaluation Criteria
The evaluator checks each generated image for:
- Top-down bird's eye view (not side view)
- Full color (not grayscale/monochrome)
- No text in the image
- Professional landscape architecture style
- Clean design suitable for technical drawings
- Recognizable plant representation
