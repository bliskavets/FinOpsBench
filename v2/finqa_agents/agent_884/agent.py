import argparse
import json
from pathlib import Path
from typing import List, Dict, Optional

# ---------------------------------------------------------------------------
# Third-party dependency – smolagents
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _make_tool
except ImportError as err:  # pragma: no cover – eval infra will have it
    raise ImportError(
        "The `smolagents` package is required for `agent.py` but is not "
        "installed in the current environment.  Install it with\n"
        "    pip install smolagents"
    ) from err

# ---------------------------------------------------------------------------
# Domain-specific Python helpers (implemented in *tools_augmented.py*)
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_adjustment_categories as _list_adjustment_categories,
    list_adjustments_in_category as _list_adjustments_in_category,
    get_adjustment_amount_by_year as _get_adjustment_amount_by_year,
    sum_numbers as _sum_numbers,
)

# ---------------------------------------------------------------------------
# Tool wrappers – we expose the pure-Python helpers as *smolagents* Tools.
# Each wrapper **must** contain a docstring that fully documents **all**
# parameters so that smolagents can derive a JSON schema.
# ---------------------------------------------------------------------------


@_make_tool
def list_adjustment_categories() -> List[Dict]:
    """Return every high-level capital-adjustment category.

    Returns:
        List[Dict]: A list where every element is a dictionary with keys:
            • id (int)   – primary-key identifier of the category.
            • name (str) – human-readable category name.
    """
    return _list_adjustment_categories()


@_make_tool
def list_adjustments_in_category(category_id: int) -> List[Dict]:
    """Enumerate all capital adjustments that belong to *category_id*.

    Args:
        category_id (int): Identifier obtained from
            ``list_adjustment_categories``.

    Returns:
        List[Dict]: A list of dictionaries (one per adjustment) with keys:
            • id (int)          – adjustment identifier.
            • description (str) – textual description of the adjustment.
    """
    return _list_adjustments_in_category(category_id)


@_make_tool
def get_adjustment_amount_by_year(adjustment_id: int, fiscal_year: int) -> int:
    """Fetch the numeric amount (in millions) for an adjustment in a given year.

    Args:
        adjustment_id (int): Identifier from ``list_adjustments_in_category``.
        fiscal_year (int):   Fiscal year of interest (e.g., 2013).

    Returns:
        int: The adjustment's amount in **millions of USD**.
    """
    return _get_adjustment_amount_by_year(adjustment_id, fiscal_year)


@_make_tool
def sum_numbers(numbers: List[int]) -> int:
    """Return the arithmetic sum of a list of integers.

    Args:
        numbers (List[int]): A list of integers to be added together.

    Returns:
        int: The computed sum of *numbers*.
    """
    return _sum_numbers(numbers)


# ---------------------------------------------------------------------------
# Helper – construct a ToolCallingAgent wired up with our four tools.
# ---------------------------------------------------------------------------

def _build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Instantiate and return a *ToolCallingAgent*.

    Args:
        model_name (str):    Name/id of the chat-model (e.g., ``gpt-3.5-turbo``).
        api_key (str|None):  API key for the model provider.
        api_base (str|None): Optional custom API base URL.

    Returns:
        ToolCallingAgent: Ready-to-use agent instance.
    """
    tools = [
        list_adjustment_categories,
        list_adjustments_in_category,
        get_adjustment_amount_by_year,
        sum_numbers,
    ]

    llm = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    agent = ToolCallingAgent(
        tools=tools,
        model=llm,
        max_steps=12,        # generous budget – not critical
        verbosity_level=1,   # concise logs (full trace saved separately)
        return_full_result=True,
    )
    return agent


# ---------------------------------------------------------------------------
# CLI entry-point – run the agent once and persist outputs.
# ---------------------------------------------------------------------------

def main():  # noqa: D401 – simple CLI function
    parser = argparse.ArgumentParser(description="Run the Basel-adjustment QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system-prompt text file")
    parser.add_argument("--output", required=True, help="File where the agent's final answer will be written")
    parser.add_argument("--output_verbose", required=True, help="JSON file capturing the full agent trace")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat-model id for the backend LLM")
    parser.add_argument("--api_key", default=None, help="API key for the LLM provider")
    parser.add_argument("--api_base", default=None, help="Optional custom base URL for the API")
    args = parser.parse_args()

    # 1⃣  Read the system prompt
    prompt = Path(args.system_prompt_file).read_text()

    # 2⃣  Instantiate agent and execute a single run
    agent = _build_agent(args.model_name, args.api_key, args.api_base)
    run_result = agent.run(prompt)
    final_answer = str(run_result.output).strip()

    # 3⃣  Persist succinct answer and the verbose reasoning trace
    Path(args.output).write_text(final_answer)

    verbose_payload = {
        "answer": final_answer,
        "messages": [
            m.model_dump() if hasattr(m, "model_dump") else str(m) for m in run_result.messages
        ],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
