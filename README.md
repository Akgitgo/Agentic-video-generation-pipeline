# Agentic Video Generation Pipeline

> LangGraph multi-agent pipeline that turns event photos and a creative brief into a rendered Remotion video reel.

![Python](https://img.shields.io/badge/Python-3.11%2B-blue)
![LangGraph](https://img.shields.io/badge/Orchestration-LangGraph-purple)
![Remotion](https://img.shields.io/badge/Video-Remotion-black)

## Overview

A LangGraph multi-agent pipeline that takes a folder of event photos and a free-text creative brief, analyzes the imagery, writes a storyboard, generates Remotion scripts, self-heals compilation errors, and renders a finished video reel.

## Key Features

- **Multi-Agent Graph:** `intent_parser → image_analyser → storyboard_writer → script_generator → compiler_fixer → renderer`
- **Self-Healing Compiler Loop:** Automatically retries and fixes script compilation failures before rendering
- **RAG Vector Store:** Local RAG store (`src.rag.vectorstore`) for style/template retrieval
- **Mock Mode:** Full pipeline and `pytest` suite runnable offline without API keys

## Tech Stack

- **Orchestration:** LangGraph, Python
- **Video Rendering:** Remotion
- **Testing:** `pytest`

## Architecture / Workflow

```text
intent_parser -> image_analyser -> storyboard_writer -> script_generator
                                                              |
                                                              v
                                                       compiler_fixer ---(success)--> renderer -> END
                                                         ^        |
                                                         |   (fail, retries exhausted)
                                          (fail, retries remain)  v
                                                         |   failure_report -> END
                                                         +--------
```

## Installation & Setup

```bash
python3 -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate
pip install -r requirements.txt
```

## Environment Variables

Copy `.env.example` to `.env` if running with live LLM keys. Mock mode requires no API keys.

## Usage Examples

```bash
# Seed the RAG vector store (idempotent)
python3 -m src.rag.vectorstore

# Run the pipeline in mock mode
python3 scripts/run_pipeline.py \
  --images sample_input_images \
  --prompt "Cinematic wedding reel, slow and emotional, warm tones, minimal text" \
  --out sample_output/my_run

# Run tests
pytest tests/ -v
```

## Roadmap

- [ ] Additional Remotion transition templates

## License & Contributing

Contributions and issues are welcome via pull requests.
