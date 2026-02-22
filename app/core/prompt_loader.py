"""app/core/prompt_loader.py
==============================
Loads .poml prompt files → LangchainPomlTemplate.

Uses the official `poml` package, which parses XML-like templates
with Jinja2 logic flows and string interpolation.
"""

from pathlib import Path
from functools import lru_cache
from poml.integration.langchain import LangchainPomlTemplate

# All .poml files live here
PROMPTS_DIR = Path(__file__).parent.parent / "prompts"


@lru_cache(maxsize=None)
def load_prompt(prompt_name: str) -> LangchainPomlTemplate:
    """Load a .poml file by name and return a LangchainPomlTemplate.

    Cached — each file is only read once per process.

    Example:
        prompt = load_prompt("qa_prompt")  # loads prompts/qa_prompt.poml
        chain = prompt | llm
        chain.invoke({"context": "...", "question": "..."})
    """
    path = PROMPTS_DIR / f"{prompt_name}.poml"
    if not path.exists():
        raise FileNotFoundError(f"Prompt file not found: {path}")

    # The actual poml integration handles everything natively
    return LangchainPomlTemplate.from_file(str(path))
