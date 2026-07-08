import argparse
import json
from pathlib import Path
from typing import Optional, List

# ---------------------------------------------------------------------------
# smolagents imports (provided in the evaluation environment)
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _make_tool
except ImportError as exc:  # pragma: no cover – infra guarantees presence
    raise ImportError(
        "The 'smolagents' package is required but not installed. "
        "Please install it via `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific helper functions (public tools from tools_augmented.py)
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_available_regions,
    get_amount_by_category_year_region,
    list_years_for_category,
    get_category_id,
    get_total_compensation_for_category_year,
    get_total_compensation_for_year,
)

# ---------------------------------------------------------------------------
# Wrap every domain function with the @tool decorator so that the LLM can call
# them.  The ONLY difference from the initial (buggy) version is that each
# docstring now uses **Google-style** sections (Args/Returns) so that
# *smolagents* can auto-generate a JSON schema without raising an exception.
# ---------------------------------------------------------------------------


@_make_tool
def list_available_regions_tool() -> List[str]:  # type: ignore[valid-type]
    """Return all geographic regions present in the database.

    Returns:
        List[str]: A list of region names such as ``["APAC", "EMEA", "North America"]``.
    """

    return list_available_regions()


@_make_tool
def get_amount_by_category_year_region_tool(category_name: str, year: int, region_name: str) -> int:
    """Return the stock-compensation amount for a *category*, *year* and *region*.

    Args:
        category_name (str): Compensation category (e.g., ``"rsus"``).
        year (int): Fiscal year (e.g., ``2008``).
        region_name (str): Geographic region (e.g., ``"EMEA"``).

    Returns:
        int: Amount in **millions** of USD for the requested triple.
    """

    return get_amount_by_category_year_region(category_name, year, region_name)


@_make_tool
def list_years_for_category_tool(category_name: str) -> List[int]:  # type: ignore[valid-type]
    """List every fiscal year that has data for *category_name*.

    Args:
        category_name (str): Compensation category (case-insensitive).

    Returns:
        List[int]: Sorted list of calendar years, e.g., ``[2006, 2007, 2008]``.
    """

    return list_years_for_category(category_name)


@_make_tool
def get_category_id_tool(category_name: str) -> int:
    """Return the internal numeric identifier for *category_name*.

    Args:
        category_name (str): Compensation category (e.g., ``"rsus"``).

    Returns:
        int: Internal database identifier for that category.
    """

    return get_category_id(category_name)


@_make_tool
def get_total_compensation_for_category_year_tool(category_name: str, year: int) -> int:
    """Return the **total** amount for *category_name* and *year* summed across regions.

    Args:
        category_name (str): Compensation category (e.g., ``"rsus"``).
        year (int): Fiscal year (e.g., ``2008``).

    Returns:
        int: Amount in millions of USD.
    """

    return get_total_compensation_for_category_year(category_name, year)


@_make_tool
def get_total_compensation_for_year_tool(year: int) -> int:
    """Return company-wide total stock-based compensation for *year*.

    Args:
        year (int): Fiscal year (e.g., ``2009``).

    Returns:
        int: Amount in millions of USD across all categories and regions.
    """

    return get_total_compensation_for_year(year)


# ---------------------------------------------------------------------------
# Helper – build the ToolCallingAgent with all wrapped tools registered
# ---------------------------------------------------------------------------

def build_agent(model_name: str = "gpt-3.5-turbo-0613", api_key: Optional[str] = None, api_base: Optional[str] = None) -> ToolCallingAgent:
    """Create and return a *ToolCallingAgent* wired to our financial tools.

    Args:
        model_name (str, optional): OpenAI chat-model name. Defaults to ``gpt-3.5-turbo-0613``.
        api_key (Optional[str], optional): OpenAI API key. Defaults to ``None``.
        api_base (Optional[str], optional): Alternate API base URL. Defaults to ``None``.

    Returns:
        ToolCallingAgent: Configured agent ready for inference.
    """

    tool_registry = [
        list_available_regions_tool,
        get_amount_by_category_year_region_tool,
        list_years_for_category_tool,
        get_category_id_tool,
        get_total_compensation_for_category_year_tool,
        get_total_compensation_for_year_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tool_registry,
        model=model,
        max_steps=15,
        verbosity_level=20,  # emit intermediate messages for debugging
        return_full_result=True,
    )


# ---------------------------------------------------------------------------
# CLI entry-point – read prompt, run agent, persist outputs
# ---------------------------------------------------------------------------


def main() -> None:  # noqa: D401
    """Run the agent on the provided system prompt and save results to disk."""

    parser = argparse.ArgumentParser(description="Run the stock-compensation QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file")
    parser.add_argument("--output", required=True, help="File to write the agent's final answer")
    parser.add_argument("--output_verbose", required=True, help="JSON file to write full agent trace")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Model name for OpenAI chat completion")
    parser.add_argument("--api_key", default=None, help="OpenAI API key (if needed)")
    parser.add_argument("--api_base", default=None, help="Alternate OpenAI API base URL (optional)")
    args = parser.parse_args()

    # 1️⃣  Read system prompt
    system_prompt = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build agent & run
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    result = agent.run(system_prompt)
    final_answer: str = str(result.output).strip()

    # 3️⃣  Persist outputs
    Path(args.output).write_text(final_answer)

    verbose_payload = {
        "answer": final_answer,
        "messages": [str(m) for m in result.messages],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
