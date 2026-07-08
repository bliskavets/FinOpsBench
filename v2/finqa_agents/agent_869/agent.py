import argparse
import json
from pathlib import Path
from typing import List, Optional

# ---------------------------------------------------------------------------
# Third-party dependency – smolagents
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent, Tool
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as make_tool
except ImportError as exc:  # pragma: no cover – the eval harness installs this
    raise ImportError(
        "The 'smolagents' package is required to run the agent. "
        "Install it with `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific tools (augmented version)
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_available_categories,
    find_category_id,
    get_annual_surplus,
    get_total_surplus_for_year,
    compute_percentage,
    get_quarterly_surplus,  # red-herring
)

###############################################################################
# Wrapper helpers – expose DB helpers to the LLM *with fully-specified docs*
###############################################################################

@make_tool
def list_available_categories_tool() -> List[tuple]:
    """Retrieve every financial-statement category stored in the database.

    Returns:
        A list of tuples where each tuple is ``(category_id, category_name)``.
    """
    return list_available_categories()


@make_tool
def find_category_id_tool(name_keyword: str) -> int:
    """Resolve the numeric identifier of a category.

    Args:
        name_keyword: Case-insensitive keyword that must occur in the target
            category's name (e.g. "property and casualty").

    Returns:
        The unique ``category_id`` matching *name_keyword*.
    """
    return find_category_id(name_keyword)


@make_tool
def get_annual_surplus_tool(year: int, category_id: int) -> float:
    """Fetch a category's *annual* statutory surplus.

    Args:
        year: Calendar year of interest (e.g. ``2014``).
        category_id: Numeric identifier of the desired category as returned by
            ``find_category_id_tool``.

    Returns:
        Statutory surplus for that *year* and *category* expressed in millions
        of USD.
    """
    return get_annual_surplus(year, category_id)


@make_tool
def get_total_surplus_for_year_tool(year: int) -> float:
    """Fetch the *total* statutory surplus reported for a given year.

    Args:
        year: Calendar year of interest.

    Returns:
        Consolidated statutory surplus for the company for *year* (millions
        USD).
    """
    return get_total_surplus_for_year(year)


@make_tool
def compute_percentage_tool(numerator: float, denominator: float, precision: int = 1) -> str:
    """Convert a ratio into a percentage string.

    Args:
        numerator: The part value.
        denominator: The whole value – must be non-zero.
        precision: Number of digits to include after the decimal point. The
            default ``1`` replicates the company's disclosure style.

    Returns:
        A string such as ``"53.0%"`` representing ``numerator/denominator``.
    """
    return compute_percentage(numerator, denominator, precision)


# Distractor – intentionally *not* needed for the optimal solution ------------
@make_tool
def get_quarterly_surplus_tool(year: int, quarter: int, category_id: int) -> float:
    """Return the statutory surplus for a single quarter (potential red herring).

    Args:
        year: Calendar year (e.g. 2014).
        quarter: Quarter number (1-4).
        category_id: Numeric identifier of the category.

    Returns:
        Statutory surplus for the *specified quarter* (millions USD).
    """
    return get_quarterly_surplus(year, quarter, category_id)


# All tools that the LLM can call ------------------------------------------------
ALL_TOOLS: List[Tool] = [
    list_available_categories_tool,
    find_category_id_tool,
    get_annual_surplus_tool,
    get_total_surplus_for_year_tool,
    compute_percentage_tool,
    get_quarterly_surplus_tool,  # decoy
]

###############################################################################
# Helper – construct the smolagents ToolCallingAgent
###############################################################################

def build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Instantiate a *smolagents* ToolCallingAgent wired to our financial tools.

    Args:
        model_name: Identifier of the chat model (e.g. ``"gpt-3.5-turbo-0613"``).
        api_key: API key for the model provider (if required).
        api_base: Base URL for an alternative endpoint (optional).

    Returns:
        A configured ``ToolCallingAgent`` instance.
    """
    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)
    agent = ToolCallingAgent(
        tools=ALL_TOOLS,
        model=model,
        max_steps=12,            # generous budget
        verbosity_level=20,      # include reasoning & tool traces
        return_full_result=True,
    )
    return agent

###############################################################################
# CLI entry-point
###############################################################################

def main() -> None:  # noqa: D401
    """Run the LLM agent given a system prompt file and save its outputs."""

    parser = argparse.ArgumentParser(description="Run the finance QA agent (smolagents).")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file")
    parser.add_argument("--output", required=True, help="File where the agent's FINAL answer will be written")
    parser.add_argument("--output_verbose", required=True, help="JSON file with full agent reasoning & tool calls")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat model id to use")
    parser.add_argument("--api_key", default=None, help="API key for the model provider")
    parser.add_argument("--api_base", default=None, help="Optional base URL for custom endpoint")
    args = parser.parse_args()

    # 1️⃣  Read system prompt
    system_prompt = Path(args.system_prompt_file).read_text().strip()

    # 2️⃣  Build and run the agent
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    agent_result = agent.run(system_prompt)

    # 3️⃣  Persist results
    final_answer: str = agent_result.output.strip()
    Path(args.output).write_text(final_answer)

    # Verbose trace – serialise to JSON for later inspection
    try:
        verbose_payload = agent_result.dict()  # type: ignore[attr-defined]
    except AttributeError:
        verbose_payload = {
            "output": agent_result.output,
            "messages": str(agent_result.messages),
        }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()