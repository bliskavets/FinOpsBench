import argparse
import json
from pathlib import Path
from typing import List, Optional, Any

# ---------------------------------------------------------------------------
# External dependency: smolagents
# ---------------------------------------------------------------------------
try:
    from smolagents.tools import tool as _make_tool
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
except ImportError as exc:  # pragma: no cover – evaluation environment must provide smolagents
    raise ImportError("The 'smolagents' package is required but not installed.") from exc

# ---------------------------------------------------------------------------
# Import the business-logic functions from the augmented tool-set
# ---------------------------------------------------------------------------
from tools_augmented import (
    get_investment_id as _get_investment_id,
    get_year_end_investment_value as _get_year_end_investment_value,
    compute_percentage_return as _compute_percentage_return,
    format_as_percent as _format_as_percent,
    list_entities as _list_entities,
    get_quarterly_value as _get_quarterly_value,
    get_yearly_dividend as _get_yearly_dividend,
)

# ---------------------------------------------------------------------------
# Wrap every domain function with @tool so that smolagents can expose it.
# Each docstring lists **all** parameters (requirement for schema generation).
# ---------------------------------------------------------------------------

@_make_tool
def get_investment_id(entity_name: str, base_date: str = "2005-12-31", base_amount: float = 100.0) -> int:
    """Return the internal identifier for the baseline $100 investment.

    Args:
        entity_name: Name of the company or index (e.g., "Masco").
        base_date:   Baseline date of the hypothetical investment. Defaults to "2005-12-31".
        base_amount: Dollar amount of the baseline investment. Defaults to 100.0.

    Returns:
        SQLite primary-key for that investment.
    """
    return _get_investment_id(entity_name, base_date, base_amount)


@_make_tool
def get_year_end_investment_value(investment_id: int, year: int) -> float:
    """Return the year-end value for a particular investment.

    Args:
        investment_id: Identifier obtained via ``get_investment_id``.
        year:          Calendar year whose 31-Dec value is requested.

    Returns:
        Dollar value (float) of the investment at year-end.
    """
    return _get_year_end_investment_value(investment_id, year)


@_make_tool
def compute_percentage_return(start_value: float, end_value: float) -> float:
    """Compute the cumulative percentage return between two monetary values.

    Args:
        start_value: Dollar value at the beginning of the period.
        end_value:   Dollar value at the end of the period.

    Returns:
        Percentage return (negative means loss).
    """
    return _compute_percentage_return(start_value, end_value)


@_make_tool
def format_as_percent(value: float, precision: int = 2) -> str:
    """Format a numeric percentage as a string with a trailing %.

    Args:
        value:      Numeric percentage (e.g., -48.489).
        precision:  Digits after the decimal point. Defaults to 2.

    Returns:
        Formatted percentage string (e.g., "-48.49%").
    """
    return _format_as_percent(value, precision)

# --------------------- supplementary / distraction tools --------------------

@_make_tool
def list_entities(entity_type: Optional[str] = None) -> List[str]:
    """List entity names stored in the DB, optionally filtering by type.

    Args:
        entity_type: "Company" | "Index" | None (no filter).

    Returns:
        List of entity names.
    """
    return _list_entities(entity_type)


@_make_tool
def get_quarterly_value(entity_name: str, year: int, quarter: int) -> float:
    """Return the (noisy) quarterly value for an investment.  Decoy tool.

    Args:
        entity_name: Name of the company/index.
        year:        Calendar year.
        quarter:     Quarter number (1-4).

    Returns:
        Dollar value at specified quarter-end.
    """
    return _get_quarterly_value(entity_name, year, quarter)


@_make_tool
def get_yearly_dividend(entity_name: str, year: int) -> float:
    """Return the dividend paid by an entity in a given year (distraction).

    Args:
        entity_name: Name of the company/index.
        year:        Fiscal year.

    Returns:
        Dividend amount in USD.
    """
    return _get_yearly_dividend(entity_name, year)

# ---------------------------------------------------------------------------
# Utility to build the ToolCallingAgent
# ---------------------------------------------------------------------------

def build_agent(model_name: str = "gpt-3.5-turbo-0613", api_key: Optional[str] = None, api_base: Optional[str] = None) -> ToolCallingAgent:
    """Instantiate a smolagents ToolCallingAgent wired with our tools.

    Args:
        model_name:  Chat model identifier.
        api_key:     Provider API key (if required).
        api_base:    Alternate base URL for OpenAI-compatible endpoints.

    Returns:
        Configured ToolCallingAgent instance.
    """

    toolset = [
        get_investment_id,
        get_year_end_investment_value,
        compute_percentage_return,
        format_as_percent,
        list_entities,
        get_quarterly_value,
        get_yearly_dividend,
    ]

    llm = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=toolset,
        model=llm,
        max_steps=12,
        verbosity_level=20,
        return_full_result=True,
    )

# ---------------------------------------------------------------------------
# Helper for serialising ChatMessage objects to JSON-compatible dicts
# ---------------------------------------------------------------------------

def _serialise_messages(messages: List[Any]) -> List[Any]:
    """Convert ChatMessage (or other) objects into JSON-serialisable dicts."""
    serialised = []
    for m in messages:
        # Newer pydantic v2 objects expose `.model_dump()`; v1 exposes `.dict()`
        if hasattr(m, "model_dump"):
            serialised.append(m.model_dump())
        elif hasattr(m, "dict"):
            serialised.append(m.dict())
        else:
            # Fallback – just store their repr
            serialised.append({"repr": repr(m)})
    return serialised

# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------

def main() -> None:  # noqa: D401
    """Run the LLM agent and persist both answer and verbose trace."""

    parser = argparse.ArgumentParser(description="Execute the shareholder-return QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt file")
    parser.add_argument("--output", required=True, help="File to write the agent's final answer")
    parser.add_argument("--output_verbose", required=True, help="JSON file for the verbose trace")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat model name")
    parser.add_argument("--api_key", default=None, help="API key for the model provider")
    parser.add_argument("--api_base", default=None, help="Alternate API base URL")

    args = parser.parse_args()

    # 1️⃣  Read system prompt ---------------------------------------------------
    system_prompt = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build & execute the agent -------------------------------------------
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    result = agent.run(system_prompt)  # RunResult has .output and .messages

    # 3️⃣  Persist the final answer --------------------------------------------
    Path(args.output).write_text(result.output.strip())

    # 4️⃣  Persist a JSON-serialisable verbose trace ---------------------------
    verbose_payload = {
        "output": result.output,
        "messages": _serialise_messages(result.messages),
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()