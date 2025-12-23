# Landscape Design Symbols

Generate professional landscape architecture symbols for plants using AI. Creates transparent PNG symbols suitable for landscape design plans and CAD software.

![Symbol Legend](examples/legend.png)

## Features

- **AI-Powered Generation**: Uses OpenAI's Responses API with gpt-5.2 and image generation
- **Self-Reflection Pipeline**: Automatically evaluates generated symbols and retries if quality criteria aren't met
- **Multiple Sizes**: Generates symbols at 1024, 512, 256, 128, 64, and 32 pixels
- **Transparent Backgrounds**: Native transparency support for easy overlay
- **Parallel Processing**: Process multiple plants simultaneously
- **Legend Generator**: Create organized legend images with size-scaled symbols

## Installation

Requires Python 3.13+

```bash
# Clone the repository
git clone https://github.com/shilad/ai-landscape-symbols.git
cd ai-landscape-symbols

# Create virtual environment
python -m venv .venv
source .venv/bin/activate  # or .venv\Scripts\activate on Windows

# Install
pip install -e .

# Set up API key
export OPENAI_API_KEY="your-key-here"
# Or create a .env file with: OPENAI_API_KEY=your-key-here
```

## Included Data

The repository includes `examples/ornamental_plants.csv` with 60 ornamental plants organized by category:

- **Trees** (10): Japanese Maples, Katsura, Serviceberry, Cherry, Plum, Peach
- **Shrubs** (16): Smoke Bush, Hydrangea, Ninebark, Butterfly Bush, Rose
- **Flowers** (11): Echinacea, Eryngium, Salvia, Bleeding Heart, Goatsbeard
- **Bulbs** (4): Allium, Daylily, Iris, Canna
- **Foliage** (10): Hosta, Heuchera, Helleborus, Amsonia, Sedum
- **Groundcover** (8): Thyme, Phlox, Juniper, Dianthus
- **Grass** (1): Hakone Grass

## Usage

### Generate Symbols

```bash
# Using included plant list
landscape-symbols -i examples/ornamental_plants.csv -o output/

# With options
landscape-symbols -i examples/ornamental_plants.csv -o output/ \
  --workers 5 \
  --max-attempts 3 \
  --reasoning low
```

### Generate Legend

```bash
landscape-legend -i examples/ornamental_plants.csv -d output/256x256 -o examples/legend.png
```

## CSV Format

```csv
name,common_name,characteristics,notes,size,category
Acer palmatum 'Orangeola',Orangeola Japanese Maple,Cascading dissected leaves,Weeping form,large,tree
Hydrangea paniculata 'Limelight',Limelight Hydrangea,Large lime-green cone flowers,Tree form available,medium,shrub
Echinacea purpurea,Purple Coneflower,Purple-pink daisy flowers,Classic native,small,flower
```

### Columns

| Column | Required | Description |
|--------|----------|-------------|
| `name` | Yes | Scientific/cultivar name |
| `common_name` | No | Display name for labels |
| `characteristics` | No | Plant features (used in generation prompt) |
| `notes` | No | Additional generation instructions |
| `size` | No | huge/large/medium/small (affects legend sizing) |
| `category` | No | tree/shrub/flower/bulb/foliage/grass/groundcover |

### Size Multipliers (for legend)

- **huge**: 3x base size
- **large**: 2x base size
- **medium**: 1.5x base size
- **small**: 1x base size (default)

## Output Structure

```
output/
├── 1024x1024/
│   ├── acer_palmatum__orangeola_.png
│   └── ...
├── 512x512/
├── 256x256/
├── 128x128/
├── 64x64/
└── 32x32/
```

## Quality Evaluation

Each generated symbol is automatically evaluated for:

- **Top-down view**: Must be bird's eye perspective
- **Full color**: No grayscale or monochrome images
- **No text**: Symbols must be purely visual
- **Landscape style**: Professional architecture symbol appearance
- **Plant representation**: Recognizable as the specified plant

Failed evaluations trigger automatic regeneration with feedback.

## License

MIT
