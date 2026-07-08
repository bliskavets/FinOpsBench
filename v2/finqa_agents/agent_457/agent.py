import argparse
import json
from pathlib import Path
from typing import Optional, List

from smolagents.models import OpenAIModel

try:
    from smolagents import ToolCallingAgent
    from smolagents.tools import tool as make_tool
except ImportError as exc:  # pragma: no cover – the eval harness installs smolagents
    raise ImportError(
        "The 'smolagents' package is required. Install it via `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific helper functions imported from our augmented toolset
# ---------------------------------------------------------------------------
from tools_augmented import (
    get_goodwill_on_date,
    get_latest_goodwill,
    get_fair_value_percent_on_date,
    get_allocated_book_value_on_date,
    list_reporting_units_by_region,
    multiply_numbers,
)

# ---------------------------------------------------------------------------
# Wrap each helper with a @tool decorator so the LLM can invoke them  
# (The docstrings **must** contain argument descriptions or smolagents will
# refuse to build the JSON schema.)
# ---------------------------------------------------------------------------


@make_tool
def get_goodwill_on_date_tool(reporting_unit_name: str, effective_date: str) -> int:  # noqa: D401
    """Return goodwill (USD millions) for a reporting unit on a given date.

    Args:
        reporting_unit_name: Human-readable name of the reporting unit (e.g. "EMEA Regional Consumer Banking").
        effective_date: Balance-sheet date in ISO-8601 format ``YYYY-MM-DD`` (e.g. "2010-12-31").

    Returns:
        Goodwill amount expressed in **millions** of U.S. dollars.
    """
    return get_goodwill_on_date(reporting_unit_name, effective_date)


@make_tool
def get_latest_goodwill_tool(reporting_unit_name: str) -> int:  # noqa: D401
    """Return the most recent goodwill (USD millions) for a reporting unit.

    Args:
        reporting_unit_name: Human-readable reporting-unit name.

    Returns:
        Latest goodwill amount (millions of USD) recorded in the database.
    """
    return get_latest_goodwill(reporting_unit_name)


@make_tool
def get_fair_value_percent_on_date_tool(reporting_unit_name: str, test_date: str) -> int:  # noqa: D401
    """Return fair-value-to-book percentage for a reporting unit on a test date.

    Args:
        reporting_unit_name: Name of the reporting unit.
        test_date: Date of the goodwill impairment test in ``YYYY-MM-DD`` format.

    Returns:
        Fair-value-to-book percentage (integer).
    """
    return get_fair_value_percent_on_date(reporting_unit_name, test_date)


@make_tool
def get_allocated_book_value_on_date_tool(reporting_unit_name: str, test_date: str) -> int:  # noqa: D401
    """Return allocated book value (USD millions) used in a fair-value test.

    Args:
        reporting_unit_name: Name of the reporting unit.
        test_date: Date the test was performed (``YYYY-MM-DD``).

    Returns:
        Allocated book value in millions of USD.
    """
    return get_allocated_book_value_on_date(reporting_unit_name, test_date)


@make_tool
def list_reporting_units_by_region_tool(region_code: str) -> List[str]:  # noqa: D401
    """List reporting-unit names that belong to a geographic region.

    Args:
        region_code: Region identifier such as ``'EMEA'``, ``'APAC'`` or ``'NA'``.

    Returns:
        A list of reporting-unit names ordered alphabetically.
    """
    return list_reporting_units_by_region(region_code)


@make_tool
def multiply_numbers_tool(a: int, b: int) -> int:  # noqa: D401
    """Multiply two integers and return the product.

    Args:
        a: First integer factor.
        b: Second integer factor.

    Returns:
        Product ``a × b`` as an integer.
    """
    return multiply_numbers(a, b)


TOOLS = [
    get_goodwill_on_date_tool,
    get_latest_goodwill_tool,
    get_fair_value_percent_on_date_tool,
    get_allocated_book_value_on_date_tool,
    list_reporting_units_by_region_tool,
    multiply_numbers_tool,
]

# ---------------------------------------------------------------------------
# Helper to construct the agent object
# ---------------------------------------------------------------------------

def build_agent(model_name: str, api_key: Optional[str] = None, api_base: Optional[str] = None) -> ToolCallingAgent:
    """Instantiate and return a smolagents ToolCallingAgent wired to our tools."""
    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)
    agent = ToolCallingAgent(
        tools=TOOLS,
        model=model,
        max_steps=10,
        verbosity_level=0,  # keep stdout clean; reasoning captured separately
        return_full_result=True,
    )
    return agent


# ---------------------------------------------------------------------------
# CLI interface
# ---------------------------------------------------------------------------

def main():  # noqa: D401
    """Run the agent on the provided system prompt and save its answer & trace."""
    parser = argparse.ArgumentParser(description="Run the synthetic-finance QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file.")
    parser.add_argument("--output", required=True, help="File where the agent's final answer will be written.")
    parser.add_argument(
        "--output_verbose",
        required=True,
        help="JSON file to persist the agent's reasoning and tool-call history.",
    )
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="OpenAI chat-model name")
    parser.add_argument("--api_key", default=None, help="OpenAI API key for the chosen model")
    parser.add_argument("--api_base", default=None, help="Alternate OpenAI API base URL (optional)")

    args = parser.parse_args()

    # 1️⃣ Read system prompt
    system_prompt: str = Path(args.system_prompt_file).read_text()

    # 2️⃣ Build and run agent
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    agent_result = agent.run(system_prompt)

    # 3️⃣ Persist results
    Path(args.output).write_text(str(agent_result.output).strip())

    # Store full reasoning & messages for debugging / evaluation
    verbose_payload = {
        "output": agent_result.output,
        "messages": [m.to_json() if hasattr(m, "to_json") else str(m) for m in agent_result.messages],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
