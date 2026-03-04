# Clara Answers Auto-Config Pipeline

This repository contains an end-to-end automation pipeline to process demo and onboarding calls, turning them into structured account memos and ready-to-use Retell Agent configuration prompts.

## Architecture

This pipeline is built entirely with Python to adhere to the zero-cost constraint and to avoid the overhead of complex N8N self-hosting. 

1. **Extractor** (`scripts/extractor.py`): Uses an LLM to parse raw transcripts and extract structured Pydantic objects. It's built on top of the OpenAI SDK, but explicitly points to a local Ollama instance (e.g., Llama 3) to remain completely free.
2. **Generator** (`scripts/generator.py`): Uses Jinja2 templating to guarantee strict prompt hygiene constraints without relying on the LLM to format the response perfectly.
3. **Orchestrator** (`workflows/run_pipeline.py`): Reads files from the `data/` directory, runs the Extractor, diffs the changes, writes the changelogs, and runs the Generator.

## File Structure

```
clara-answers-assignment/
├── data/
│   ├── demo_account1.txt           # Input demo transcript
│   └── onboarding_account1.txt     # Input onboarding transcript
├── scripts/
│   ├── extractor.py                # LLM extraction logic
│   └── generator.py                # Jira/Prompt generation
├── workflows/
│   └── run_pipeline.py             # Main orchestrator script
├── outputs/
│   └── accounts/
│       └── account1/
│           ├── v1/                 # Generated from Demo
│           │   ├── memo.json
│           │   └── agent_spec.json
│           └── v2/                 # Generated from Onboarding
│               ├── memo.json
│               └── agent_spec.json
└── changelog/
    └── changes_account1.md         # Auto-generated diffs
```

## Setup Instructions

### 1. Prerequisites
- Python 3.10+
- [Ollama](https://ollama.com/) installed locally (for zero-cost LLM execution)

### 2. Environment Setup

```bash
# Clone or navigate to the directory
cd clara-answers-assignment

# Set up virtual environment
python -m venv venv
source venv/bin/activate  # On Windows: .\venv\Scripts\activate

# Install requirements
pip install openai pydantic python-dotenv deepdiff jinja2
```

### 3. Local LLM Setup

To maintain the zero-cost constraint, this pipeline uses a local LLM via Ollama. 

1. Start Ollama.
2. Pull the model:
```bash
ollama run llama3
```

*(Note: The `scripts/extractor.py` is configured by default to point to `http://localhost:11434/v1` and use the `llama3` model. You can modify this via a `.env` file if needed by setting `OLLAMA_BASE_URL` and `LLM_MODEL`).*

### 4. Running the Pipeline

Place your data files into the `data/` folder following the naming convention: 
- `demo_{account_id}.txt`
- `onboarding_{account_id}.txt`

Then run the orchestrator:

```bash
python -m workflows.run_pipeline
```

The orchestrator will:
1. Process all demo files to generate `v1` outputs.
2. Process all onboarding files to generate `v2` outputs and a diffed changelog.

You will find the outputs in the `outputs/accounts/` and `changelog/` directories.

## Retell Setup and Integration

The output file `agent_spec.json` contains the exact `system_prompt` and basic configuration parameters needed for Retell. 

If using the free tier of Retell without API access, follow these manual steps:
1. Go to the Retell Dashboard -> Agents.
2. Click "Create Agent".
3. Copy the `system_prompt` string from `outputs/accounts/{account_id}/v{version}/agent_spec.json`.
4. Paste it into the "Prompt" block in Retell.
5. Set the Voice based on the `voice` block in the spec (e.g., Elevenlabs Sarah).

## Limitations and Future Improvements
- **LLM Speed/Quality Bias**: Local LLMs (like Llama 3 8B) perform reasonably well on extraction but can sometimes miss context depending on prompt engineering. In production, Claude 3.5 Sonnet or GPT-4o are far superior for complex transcript extraction.
- **Robust Orchestrator**: While Python serves as a functional orchestrator here, moving to a state-managed orchestration engine like Temporal or Prefect would be ideal for production retry logic, monitoring, and scheduling.
- **Webhook Integration**: Real implementations would use webhooks (e.g., FastAPI) to receive calls directly as they finish instead of reading from local files.
