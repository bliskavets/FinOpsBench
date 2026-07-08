import argparse
import json
from pathlib import Path
from typing import List, Optional

# ---------------------------------------------------------------------------
# Third-party dependency: smolagents                                            
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _tool
except ImportError as exc:  # pragma: no cover
    raise ImportError(
        "The 'smolagents' package is required to run the agent. "
        "Install it with `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific low-level Python helpers (AUGMENTED toolset)                
# ---------------------------------------------------------------------------
from tools_augmented import (
    search_canonical_categories,
    list_aliases_for_category,
    resolve_to_canonical,
    get_amount_for_year,
    calculate_difference,
)

###############################################################################
# Wrap each helper in a smolagents tool with *proper* docstrings              #
###############################################################################

@_tool
def search_canonical_categories_tool(keyword: str) -> List[str]:
    """Search canonical categories that contain a given *keyword*.

    Args:
        keyword: Sub-string to look for (case-insensitive).

    Returns:
        A list of canonical category names whose *canonical_name* field
        contains the supplied keyword.  The list is alphabetically sorted.
    """
    return search_canonical_categories(keyword)


@_tool
def list_aliases_for_category_tool(canonical_name: str) -> List[str]:
    """List every textual alias for a *canonical* category.

    Args:
        canonical_name: The exact canonical category name as stored in the
            database.

    Returns:
        A list of alias strings associated with *canonical_name* (can be
        empty if the category has no aliases).
    """
    return list_aliases_for_category(canonical_name)


@_tool
def resolve_to_canonical_tool(text: str) -> str:
    """Resolve arbitrary *text* to its canonical category.

    Args:
        text: Either a canonical name or any known alias (case/spacing is
            ignored).

    Returns:
        The canonical category name that corresponds to *text*.
    """
    return resolve_to_canonical(text)


@_tool
def get_amount_for_year_tool(canonical_name: str, year: int) -> int:
    """Retrieve the amount (in millions of USD) for a category & year.

    Args:
        canonical_name: Canonical category name.
        year: Fiscal year (e.g., 2012).

    Returns:
        Amount expressed in millions of USD.
    """
    return get_amount_for_year(canonical_name, year)


@_tool
def calculate_difference_tool(newer_value: int, older_value: int) -> int:
    """Compute *newer_value − older_value*.

    Args:
        newer_value: The more recent numeric value.
        older_value: The older numeric value.

    Returns:
        The arithmetic difference (may be negative).
    """
    return calculate_difference(newer_value, older_value)


TOOLS = [
    search_canonical_categories_tool,
    list_aliases_for_category_tool,
    resolve_to_canonical_tool,
    get_amount_for_year_tool,
    calculate_difference_tool,
]

###############################################################################
# Helper to build the ToolCallingAgent                                        
###############################################################################

def build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Instantiate a ToolCallingAgent wired to our finance tools."""

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)
    agent = ToolCallingAgent(
        model=model,
        tools=TOOLS,
        max_steps=12,          # optimal plan uses ~5 steps
        verbosity_level=20,    # include reasoning in verbose JSON
        return_full_result=True,
    )
    return agent

###############################################################################
# CLI entry-point                                                             
###############################################################################

def main() -> None:  # noqa: D401
    """Run the LLM agent with the provided system prompt and persist outputs."""

    parser = argparse.ArgumentParser(description="Run the collateralised-agreements QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system-prompt text file")
    parser.add_argument("--output", required=True, help="Path for the agent's *final answer*")
    parser.add_argument("--output_verbose", required=True, help="Path for verbose JSON trace")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat model name")
    parser.add_argument("--api_key", default=None, help="OpenAI API key")
    parser.add_argument("--api_base", default=None, help="Optional custom OpenAI API base URL")
    args = parser.parse_args()

    # 1️⃣  Read system prompt --------------------------------------------------
    system_prompt: str = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build and invoke agent ---------------------------------------------
    agent = build_agent(args.model_name, args.api_key, args.api_base)
    run_result = agent.run(system_prompt)
    final_answer: str = run_result.output.strip()

    # 3️⃣  Persist outputs -----------------------------------------------------
    Path(args.output).write_text(final_answer)

    # Detailed trace for debugging / evaluation
    verbose_payload = {
        "answer": final_answer,
        "messages": [m.model_dump() if hasattr(m, "model_dump") else str(m) for m in run_result.messages],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()