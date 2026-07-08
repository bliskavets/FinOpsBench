import argparse
import json
from pathlib import Path
from typing import Any, List, Optional

# ---------------------------------------------------------------------------
# External dependency – smolagents (available in the evaluation environment)
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as make_tool
except ImportError as exc:  # pragma: no cover
    raise ImportError(
        "The 'smolagents' package is required but not installed.\n"
        "Install it with:   pip install smolagents"
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific helpers imported from our *augmented* tool-set
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_all_entities,
    search_entities_by_keyword,
    get_entity_type,
    list_available_cumulative_dates,
    get_cumulative_basis_value,
    get_first_and_last_cumulative_values,
    get_fiscal_year_end_date,
    calculate_percentage_return,
    get_latest_dividend,  # decoy – not required for the optimal plan
)

###############################################################################
#                           Tool wrappers (LLM API)                          #
###############################################################################
# NOTE:   smolagents' `@tool` decorator inspects the function *signature* and
#         its *docstring* to build a JSON schema.  Therefore each parameter
#         **must** have a description in the docstring (Google/Numpy style).
###############################################################################


@make_tool
def list_all_entities_tool() -> list:  # noqa: D401
    """Return every company / index name contained in the finance database."""

    return list_all_entities()


@make_tool
def search_entities_by_keyword_tool(keyword: str) -> list:  # noqa: D401
    """Find entities whose name contains the *keyword* (case-insensitive).

    Args:
        keyword: Sub-string to search for inside entity names (e.g. "apple").

    Returns:
        A list of matching entity names.
    """

    return search_entities_by_keyword(keyword)


@make_tool
def get_entity_type_tool(name: str) -> str:  # noqa: D401
    """Return whether *name* refers to a **company** or an **index**.

    Args:
        name: Exact entity name as stored in the database.

    Returns:
        The string "company" or "index" (empty string if not found).
    """

    etype = get_entity_type(name)
    return etype if etype is not None else ""


@make_tool
def list_available_cumulative_dates_tool(entity_name: str) -> list:  # noqa: D401
    """List dates for which *entity_name* has cumulative-return values.

    Args:
        entity_name: Exact company / index name.

    Returns:
        A list of ISO date strings (YYYY-MM-DD) sorted in ascending order.
    """

    return list_available_cumulative_dates(entity_name)


@make_tool
def get_cumulative_basis_value_tool(entity_name: str, date_iso: str) -> float:  # noqa: D401
    """Fetch the $100-basis cumulative value for *entity_name* on *date_iso*.

    Args:
        entity_name: Exact name of the company / index.
        date_iso: Date in ISO format (YYYY-MM-DD).

    Returns:
        The cumulative value as a float. ``NaN`` if no data exists.
    """

    val = get_cumulative_basis_value(entity_name, date_iso)
    return float(val) if val is not None else float("nan")


@make_tool
def get_first_and_last_cumulative_values_tool(entity_name: str) -> list:  # noqa: D401
    """Return first & last cumulative values available for *entity_name*.

    Args:
        entity_name: Name of the company / index.

    Returns:
        A list ``[earliest_date, earliest_val, latest_date, latest_val]``.
        Empty list if no data found.
    """

    tpl = get_first_and_last_cumulative_values(entity_name)
    return list(tpl) if tpl is not None else []


@make_tool
def get_fiscal_year_end_date_tool(year: int) -> str:  # noqa: D401
    """Return the fiscal-year-end ISO date for *year* (always September-30).

    Args:
        year: Four-digit calendar year (e.g. 2011).

    Returns:
        The string "YYYY-09-30".
    """

    return get_fiscal_year_end_date(year)


@make_tool
def calculate_percentage_return_tool(start_value: float, end_value: float) -> float:  # noqa: D401
    """Compute the percentage change from *start_value* to *end_value*.

    Args:
        start_value: Starting cumulative value.
        end_value: Ending cumulative value.

    Returns:
        Percentage change rounded to the nearest whole percent.
    """

    return calculate_percentage_return(start_value, end_value)


# -------------------------- Distraction tool --------------------------------
@make_tool
def get_latest_dividend_tool(entity_name: str) -> list:  # noqa: D401
    """Return the latest dividend record for *entity_name*, if any.

    Args:
        entity_name: Exact company name.

    Returns:
        A two-element list ``[ex_date, amount]`` or empty list if none exist.
    """

    res = get_latest_dividend(entity_name)
    return list(res) if res is not None else []

###############################################################################
#                           Agent construction                               #
###############################################################################

def build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Instantiate a smolagents ``ToolCallingAgent`` wired to our toolset."""

    tool_registry = [
        list_all_entities_tool,
        search_entities_by_keyword_tool,
        get_entity_type_tool,
        list_available_cumulative_dates_tool,
        get_cumulative_basis_value_tool,
        get_first_and_last_cumulative_values_tool,
        get_fiscal_year_end_date_tool,
        calculate_percentage_return_tool,
        get_latest_dividend_tool,  # intentionally irrelevant
    ]

    llm = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tool_registry,
        model=llm,
        max_steps=12,
        verbosity_level=0,  # reasoning is captured separately
        return_full_result=True,
    )

###############################################################################
#              Utility – make ChatMessage objects JSON serialisable           #
###############################################################################

def _serialise_messages(messages) -> list:
    """Convert smolagents ChatMessage objects into plain dicts for JSON."""
    out: List[Any] = []
    for msg in messages:
        for attr in ("model_dump", "dict", "_asdict"):
            if hasattr(msg, attr):
                try:
                    out.append(getattr(msg, attr)())
                    break
                except Exception:  # pragma: no cover
                    pass
        else:
            out.append(str(msg))
    return out

###############################################################################
#                                CLI entry-point                             #
###############################################################################

def main() -> None:  # noqa: D401 – imperative script
    """Run the LLM agent and save both its answer and reasoning trace."""

    parser = argparse.ArgumentParser(description="Run the Apple 5-year return QA agent")
    parser.add_argument("--system_prompt_file", required=True)
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613")
    parser.add_argument("--api_key", default=None)
    parser.add_argument("--api_base", default=None)
    parser.add_argument("--output", required=True, help="File to write the agent's answer")
    parser.add_argument("--output_verbose", required=True, help="JSON file capturing agent reasoning + tool calls")
    args = parser.parse_args()

    # 1️⃣  Load system prompt
    system_prompt = Path(args.system_prompt_file).read_text(encoding="utf-8")

    # 2️⃣  Build & run agent
    agent = build_agent(args.model_name, args.api_key, args.api_base)
    result = agent.run(system_prompt)
    final_answer: str = result.output.strip()

    # 3️⃣  Persist outputs
    Path(args.output).write_text(final_answer, encoding="utf-8")

    verbose_payload: dict[str, Any] = {
        "answer": final_answer,
        "messages": _serialise_messages(result.messages),
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2), encoding="utf-8")


if __name__ == "__main__":  # pragma: no cover
    main()