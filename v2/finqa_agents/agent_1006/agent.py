import argparse
import json
from pathlib import Path
from typing import List, Optional

# ---------------------------------------------------------------------------
# Third-party – smolagents LLM / tool framework
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _tool
except ImportError as exc:  # pragma: no cover – evaluation image will have it
    raise ImportError(
        "The 'smolagents' package is required.  Install it with `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific helpers (talk directly to the SQLite DB)
# ---------------------------------------------------------------------------
from tools_augmented import (
    find_category_id_by_alias,
    get_category_name,
    get_fy_cash_flow,
    magnitude,
    ratio,
    list_income_statement_categories,
    get_quarterly_cash_flows,
)

# Ensure the *augmented* database exists before any tool is invoked ----------
from synthetic_db_generator_augmented import build_database  # noqa: E402
build_database(Path("synthetic_finance.db"))

# ---------------------------------------------------------------------------
# Wrap each helper into a smolagents-compatible Tool with fully-specified
# docstrings so that JSON schema generation succeeds.
# ---------------------------------------------------------------------------

@_tool
def find_category_id_by_alias_tool(alias: str) -> int:
    """Translate a human-readable alias to the internal *category_id*.

    Args:
        alias: A business friendly category label such as
            "investing activities" or "financing activities".

    Returns:
        The integer identifier used internally by the finance database for
        the supplied alias.
    """
    return find_category_id_by_alias(alias)


@_tool
def get_category_name_tool(category_id: int) -> str:
    """Return the canonical category *name* for a given internal ID.

    Args:
        category_id: Numeric identifier obtained from
            ``find_category_id_by_alias_tool``.

    Returns:
        The canonical (database) name of the category.
    """
    return get_category_name(category_id)


@_tool
def get_fy_cash_flow_tool(year: int, category_id: int) -> float:
    """Fetch the signed full-year cash-flow amount for a category.

    Args:
        year: Fiscal year (e.g. ``2005``).
        category_id: Internal identifier for the desired cash-flow category.

    Returns:
        The signed cash-flow figure (millions of USD).  Out-flows are negative.
    """
    return get_fy_cash_flow(year, category_id)


@_tool
def magnitude_tool(value: float) -> float:
    """Convert a signed number to its absolute magnitude.

    Args:
        value: Signed numeric value (may be positive or negative).

    Returns:
        Absolute value of *value* (always non-negative).
    """
    return magnitude(value)


@_tool
def ratio_tool(numerator: float, denominator: float, decimals: int = 2) -> float:
    """Compute ``numerator / denominator`` rounded to *decimals* places.

    Args:
        numerator: Value to appear in the numerator of the division.
        denominator: Value to appear in the denominator of the division.
        decimals: Number of decimal places to round the result to.  Defaults
            to ``2``.

    Returns:
        The rounded ratio as a floating-point number.
    """
    return ratio(numerator, denominator, decimals)


# ------------------------ supplementary / distractor tools -----------------

@_tool
def list_income_statement_categories_tool() -> List[str]:
    """Return *income-statement* category names.

    This helper is **not** required for the optimal solution path but is
    exposed to enlarge the tool-selection search space.

    Returns:
        A list of income-statement category names.
    """
    return list_income_statement_categories()


@_tool
def get_quarterly_cash_flows_tool(year: int, alias: str) -> List[float]:
    """Return the four quarterly cash-flow figures for a category.

    Args:
        year: Fiscal year (e.g. ``2005``).
        alias: Human-readable category alias such as "investing activities".

    Returns:
        A list with four floats corresponding to Q1 … Q4 figures.  Mostly a
        distraction for this specific task.
    """
    return get_quarterly_cash_flows(year, alias)


# ---------------------------------------------------------------------------
# Helper – build the ToolCallingAgent instance
# ---------------------------------------------------------------------------

def build_agent(
    model_name: str = "gpt-3.5-turbo-0613",
    *,
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> ToolCallingAgent:
    """Return a ready-configured ToolCallingAgent wired to our tools."""

    tool_objs = [
        find_category_id_by_alias_tool,
        get_category_name_tool,
        get_fy_cash_flow_tool,
        magnitude_tool,
        ratio_tool,
        list_income_statement_categories_tool,
        get_quarterly_cash_flows_tool,
    ]

    llm = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    agent = ToolCallingAgent(
        tools=tool_objs,
        model=llm,
        max_steps=10,
        verbosity_level=10,
        return_full_result=True,
    )
    return agent


# ---------------------------------------------------------------------------
# CLI entry-point expected by the evaluation harness
# ---------------------------------------------------------------------------

def main() -> None:  # noqa: D401 – imperative mood is fine
    """Run the agent on the supplied system prompt and persist the outputs."""

    parser = argparse.ArgumentParser(description="Execute the financial QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt file.")
    parser.add_argument("--output", required=True, help="File where the agent's answer will be written.")
    parser.add_argument("--output_verbose", required=True, help="JSON file for reasoning & tool call trace.")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="OpenAI model name.")
    parser.add_argument("--api_key", default=None, help="OpenAI API key.")
    parser.add_argument("--api_base", default=None, help="OpenAI base URL override.")
    args = parser.parse_args()

    # 1️⃣  Load the system prompt
    system_prompt = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build & run the agent
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    run_result = agent.run(system_prompt)

    # 3️⃣  Persist outputs
    Path(args.output).write_text(run_result.output.strip())

    verbose_payload = {
        "answer": run_result.output,
        "messages": [str(m) for m in run_result.messages],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
