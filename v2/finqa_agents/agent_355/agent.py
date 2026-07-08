import argparse
import json
from pathlib import Path
from typing import List, Dict, Any, Optional

# ---------------------------------------------------------------------------
# External dependency: smolagents
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.tools import tool as _tool
    from smolagents.models import OpenAIModel
except ImportError as exc:  # pragma: no cover – expected to exist in eval env
    raise ImportError(
        "The 'smolagents' python package is required. Install with `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific helper functions coming from our augmented toolset
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_allowance_type_codes,
    get_type_id,
    list_fiscal_years_for_type,
    get_allowance_balance,
    compute_average,
    get_total_revenue,
    get_total_expense,
    search_allowance_types_by_keyword,
)

# ---------------------------------------------------------------------------
# Wrap each helper with the @tool decorator so that the LLM can call it.
# Each docstring follows *Google* style so that smolagents can build a JSON
# schema automatically.
# ---------------------------------------------------------------------------


@_tool
def list_allowance_type_codes_tool() -> List[str]:
    """Return every allowance category code present in the finance database."""

    return list_allowance_type_codes()


@_tool
def get_type_id_tool(code: str) -> int:
    """Return the numeric identifier for an allowance *code*.

    Args:
        code: The human-readable allowance code (e.g. "BAD_DEBT").

    Returns:
        The internal integer id corresponding to *code*.
    """

    return get_type_id(code)


@_tool
def list_fiscal_years_for_type_tool(type_id: int, descending: bool = True) -> List[int]:
    """List fiscal years that have data for the specified allowance *type_id*.

    Args:
        type_id: Numeric id of the allowance category.
        descending: Whether to sort the years in descending order.  Defaults to
            *True* (most-recent first).

    Returns:
        A list of fiscal years (integers) for which the database contains data
        for that allowance type.
    """

    return list_fiscal_years_for_type(type_id, descending=descending)


@_tool
def get_allowance_balance_tool(type_id: int, year: int) -> int:
    """Return the year-end allowance balance for *type_id* and *year*.

    Args:
        type_id: Numeric id of the allowance category (e.g. the value returned
            by ``get_type_id_tool`` for "BAD_DEBT").
        year: Fiscal year of interest (e.g. 2012).

    Returns:
        Balance in *thousands* of U.S. dollars held in the allowance account at
        31-Dec of the given year.
    """

    return get_allowance_balance(type_id, year)


@_tool
def compute_average_tool(values: List[int]) -> int:
    """Compute the arithmetic mean of *values* and round to the nearest int.

    Args:
        values: A list of integer numbers.

    Returns:
        The average of the supplied values, rounded to the nearest whole
        number.
    """

    return compute_average(values)


# ---------------------------------------------------------------------------
# Distractor / supplementary tools (not required to answer the question)
# ---------------------------------------------------------------------------


@_tool
def get_total_revenue_tool(year: int) -> int:
    """Return total revenue (in millions USD) for *year*.

    Args:
        year: Fiscal year.

    Returns:
        Company revenue expressed in *millions* of U.S. dollars.
    """

    return get_total_revenue(year)


@_tool
def get_total_expense_tool(year: int) -> int:
    """Return total expense (in millions USD) for *year*.

    Args:
        year: Fiscal year.

    Returns:
        Company expense expressed in *millions* of U.S. dollars.
    """

    return get_total_expense(year)


@_tool
def search_allowance_types_by_keyword_tool(keyword: str) -> List[Dict[str, Any]]:
    """Search allowance types whose description contains *keyword*.

    Args:
        keyword: Sub-string to search for within the description field of the
            ``allowance_type`` table.

    Returns:
        A list of dictionaries, each with keys ``id`` and ``code``.
    """

    rows = search_allowance_types_by_keyword(keyword)
    return [{"id": rid, "code": code} for rid, code in rows]


# ---------------------------------------------------------------------------
# Helper to build the ToolCallingAgent
# ---------------------------------------------------------------------------

def build_agent(
    model_name: str = "gpt-3.5-turbo-0613",
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> ToolCallingAgent:
    """Instantiate and return a smolagents ``ToolCallingAgent`` wired to tools.

    Args:
        model_name: Chat model to use (e.g. ``gpt-3.5-turbo-0613``).
        api_key: Provider API key.
        api_base: Optional custom API base URL.

    Returns:
        A ready-to-run ``ToolCallingAgent`` instance.
    """

    tools = [
        list_allowance_type_codes_tool,
        get_type_id_tool,
        list_fiscal_years_for_type_tool,
        get_allowance_balance_tool,
        compute_average_tool,
        get_total_revenue_tool,      # distraction
        get_total_expense_tool,      # distraction
        search_allowance_types_by_keyword_tool,  # distraction
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tools,
        model=model,
        max_steps=12,
        return_full_result=True,  # capture reasoning & tool calls
    )


# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------

def main() -> None:  # noqa: D401
    """Run the LLM agent with the provided system prompt and persist outputs."""

    parser = argparse.ArgumentParser(description="Execute the finance QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to system prompt text file")
    parser.add_argument("--output", required=True, help="File where the agent's final answer will be written")
    parser.add_argument(
        "--output_verbose",
        required=True,
        help="JSON file where the agent's reasoning / tool calls will be stored",
    )
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat model name to use")
    parser.add_argument("--api_key", default=None, help="API key for the model provider")
    parser.add_argument("--api_base", default=None, help="Optional custom API base URL")
    args = parser.parse_args()

    # 1️⃣  Read system prompt
    system_prompt = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build agent & run
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    agent_result = agent.run(system_prompt)

    answer_text = agent_result.output.strip()

    # 3️⃣  Persist outputs
    Path(args.output).write_text(answer_text)

    verbose_payload = {
        "answer": answer_text,
        "messages": [
            m.model_dump() if hasattr(m, "model_dump") else str(m) for m in agent_result.messages
        ],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
