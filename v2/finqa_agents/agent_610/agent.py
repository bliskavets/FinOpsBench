import argparse
import json
from pathlib import Path
from typing import List, Optional

# ---------------------------------------------------------------------------
# Third-party dependency – the evaluation harness is expected to supply the
# *smolagents* package.  We check for it explicitly so that any installation
# problem surfaces as a clear error message.
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent, Tool
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _make_tool
except ImportError as exc:  # pragma: no cover
    raise ImportError(
        "The 'smolagents' Python package is required but not installed. "
        "Install it with `pip install smolagents` before running this script."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific helper functions (wrapped from our augmented tool layer)
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_all_entities,
    get_entity_type,
    list_years_for_entity,
    get_most_recent_year,
    get_cumulative_return,
    compare_two_numbers,
    # Distraction / optional utilities
    average_daily_price,
    entities_by_sector,
)

###############################################################################
#  Tool wrappers                                                              #
###############################################################################
# NOTE: *smolagents* requires that every parameter mentioned in the function
#       signature is **also** documented inside the docstring.  If a parameter
#       is missing from the "Args:" section the library raises the exact
#       runtime error we observed earlier.  All docstrings below therefore
#       list each argument explicitly.
###############################################################################

@_make_tool
def list_all_entities_tool() -> List[str]:
    """Return the names of all entities (stocks or indices) in the database."""

    return list_all_entities()


@_make_tool
def get_entity_type_tool(entity_name: str) -> str:
    """Return the type of *entity_name* (e.g. "stock" or "index").

    Args:
        entity_name: The exact name of the entity whose type you want to know.

    Returns:
        A string such as "stock" or "index".
    """

    return get_entity_type(entity_name)


@_make_tool
def list_years_for_entity_tool(entity_name: str) -> List[int]:
    """List every year for which \*cumulative-return\* data exists.

    Args:
        entity_name: The entity whose available years should be returned.

    Returns:
        A list of years sorted in ascending order (e.g. [2012, 2013, …]).
    """

    return list_years_for_entity(entity_name)


@_make_tool
def get_most_recent_year_tool(entity_name: str) -> int:
    """Return the latest year with data for *entity_name*.

    Args:
        entity_name: The entity whose latest data year is requested.

    Returns:
        The most recent year as an integer (e.g. 2017).
    """

    return get_most_recent_year(entity_name)


@_make_tool
def get_cumulative_return_tool(entity_name: str, year: int) -> float:
    """Return the cumulative total return for the given *entity* and *year*.

    Args:
        entity_name: The entity of interest.
        year:        The fiscal year (e.g. 2017).

    Returns:
        The cumulative total return in USD.
    """

    return get_cumulative_return(entity_name, year)


@_make_tool
def compare_two_numbers_tool(a: float, b: float) -> str:
    """Compare two numeric values.

    Args:
        a: First value.
        b: Second value.

    Returns:
        One of the strings "greater", "less", or "equal" describing *a*
        relative to *b*.
    """

    return compare_two_numbers(a, b)

# ---------------------------------------------------------------------------
#  Supplementary (non-essential) tools – introduce a bit of noise             
# ---------------------------------------------------------------------------

@_make_tool
def average_daily_price_tool(entity_name: str, year: int) -> float:
    """Return the average close price for *entity_name* in *year*.

    Args:
        entity_name: The entity whose average price you want.
        year:        Calendar year (YYYY).

    Returns:
        The arithmetic mean of all available daily closing prices.
    """

    return average_daily_price(entity_name, year)


@_make_tool
def entities_by_sector_tool(sector_name: str) -> List[str]:
    """Return all entities that belong to *sector_name*.

    Args:
        sector_name: The economic sector (e.g. "Financials").

    Returns:
        A list of entity names that are mapped to the specified sector.
    """

    return entities_by_sector(sector_name)


###############################################################################
#  Agent factory                                                              #
###############################################################################

def build_agent(
    model_name: str = "gpt-3.5-turbo-0613",
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> ToolCallingAgent:
    """Create a *smolagents* ToolCallingAgent wired to our finance tools.

    Args:
        model_name: Name of the OpenAI chat model to use.
        api_key:    OpenAI API key.
        api_base:   Optional override for OpenAI's base URL.

    Returns:
        A configured ToolCallingAgent ready for inference.
    """

    tools: List[Tool] = [
        list_all_entities_tool,
        get_entity_type_tool,
        list_years_for_entity_tool,
        get_most_recent_year_tool,
        get_cumulative_return_tool,
        compare_two_numbers_tool,
        # extras
        average_daily_price_tool,
        entities_by_sector_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    agent = ToolCallingAgent(
        tools=tools,
        model=model,
        max_steps=12,          # generous but bounded
        verbosity_level=20,    # capture reasoning & tool calls
        return_full_result=True,
    )
    return agent


###############################################################################
#  CLI wrapper – orchestrates the full run                                    #
###############################################################################

def main() -> None:  # noqa: D401  – simple imperative entry-point
    """Execute the LLM agent and save both the final answer and verbose trace."""

    parser = argparse.ArgumentParser(description="Run the financial QA agent")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file")
    parser.add_argument("--output", required=True, help="File where the agent's final answer will be written")
    parser.add_argument("--output_verbose", required=True, help="JSON file to store detailed agent trace")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="OpenAI chat-model name")
    parser.add_argument("--api_key", default=None, help="OpenAI API key")
    parser.add_argument("--api_base", default=None, help="OpenAI base URL (optional)")
    args = parser.parse_args()

    # 1️⃣  Read user-provided system prompt
    system_prompt = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build agent and run
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    result = agent.run(system_prompt)

    # 3️⃣  Persist the outputs
    Path(args.output).write_text(result.output.strip())

    verbose_payload = {
        "output": result.output,
        # The Message objects implement pydantic's BaseModel – we serialise via model_dump() when available.
        "messages": [m.model_dump() if hasattr(m, "model_dump") else str(m) for m in result.messages],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":  # pragma: no cover
    main()
