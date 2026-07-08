import argparse
import json
from pathlib import Path
from typing import List, Tuple, Optional

# ---------------------------------------------------------------------------
# External dependency – smolagents must be available in the evaluation env.
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.tools import tool  # decorator that turns a Python fn → Tool
    from smolagents.models import OpenAIModel
except ImportError as exc:  # pragma: no cover – eval infra must have smolagents
    raise ImportError(
        "The 'smolagents' package is required but not installed. "
        "Install it via `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific helpers imported from our augmented toolset
# ---------------------------------------------------------------------------
from tools_augmented import (
    search_companies,
    list_fiscal_years,
    list_cash_flow_categories_for_company,
    get_cash_flow_amount,
    get_operating_cash_flow,
    compute_absolute_percentage_change,
)

###############################################################################
# 🔧 TOOL WRAPPERS – every function MUST have complete type-hints & docstrings
###############################################################################


@tool
def search_companies_tool(keyword: str) -> List[Tuple[str, str]]:
    """Search for companies whose ticker or name contains *keyword*.

    Args:
        keyword: Free-text search keyword (case-insensitive).
    Returns:
        A list of ``(ticker, full_name)`` tuples sorted alphabetically by ticker.
    """
    return search_companies(keyword)


@tool
def list_fiscal_years_tool(ticker: str) -> List[int]:
    """List the fiscal years for which any cash-flow data exist for *ticker*.

    Args:
        ticker: Company stock-ticker symbol (case-insensitive).
    Returns:
        Sorted list of integer fiscal years, e.g. ``[2008, 2009, 2010]``.
    """
    return list_fiscal_years(ticker)


@tool
def list_cash_flow_categories_for_company_tool(ticker: str) -> List[str]:
    """Return all distinct cash-flow line-item names stored for *ticker*.

    This is useful when the exact label is unknown and pattern matching is
    required.

    Args:
        ticker: Company stock-ticker symbol (case-insensitive).
    Returns:
        Alphabetically sorted list of cash-flow category names (lower-case strings).
    """
    return list_cash_flow_categories_for_company(ticker)


@tool
def get_cash_flow_amount_tool(ticker: str, fiscal_year: int, category_name: str) -> int:
    """Fetch the signed cash-flow amount (USD thousands) for the given inputs.

    Args:
        ticker: Company ticker symbol.
        fiscal_year: Fiscal year (e.g. ``2010``).
        category_name: Exact cash-flow line-item name.
    Returns:
        Signed integer – positive for inflows, negative for outflows.
    """
    return get_cash_flow_amount(ticker, fiscal_year, category_name)


@tool
def get_operating_cash_flow_tool(ticker: str, fiscal_year: int) -> int:
    """Return the *operating* cash-flow figure for the given company and year.

    Args:
        ticker: Company ticker symbol.
        fiscal_year: Fiscal year (e.g. ``2010``).
    Returns:
        Signed integer (thousands of USD) for the category
        ``"net cash provided by operating activities"``.
    """
    return get_operating_cash_flow(ticker, fiscal_year)


@tool
def compute_absolute_percentage_change_tool(new_value: int, old_value: int) -> float:
    """Compute the percentage change in absolute magnitude between two values.

    Formula: ``(|new_value| − |old_value|) / |old_value| × 100``.

    Args:
        new_value: New signed value.
        old_value: Old signed value.
    Returns:
        Percentage change expressed as a Python ``float``.
    """
    return compute_absolute_percentage_change(new_value, old_value)


###############################################################################
# 🧠 Helper that constructs a ready-to-use ToolCallingAgent instance
###############################################################################

def build_agent(
    model_name: str = "gpt-3.5-turbo-0613",
    *,
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> ToolCallingAgent:
    """Create and return a ``ToolCallingAgent`` wired to the wrappers above."""

    tool_objects = [
        search_companies_tool,
        list_fiscal_years_tool,
        list_cash_flow_categories_for_company_tool,
        get_cash_flow_amount_tool,
        get_operating_cash_flow_tool,  # distraction but available
        compute_absolute_percentage_change_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    agent = ToolCallingAgent(
        tools=tool_objects,
        model=model,
        max_steps=12,          # optimal plan needs ~5 steps
        verbosity_level=20,    # include reasoning & tool-call traces
        return_full_result=True,
    )
    return agent


###############################################################################
# 🚀 CLI ENTRY-POINT – expected by the evaluation harness
###############################################################################

def main() -> None:  # noqa: D401 – simple CLI
    parser = argparse.ArgumentParser(description="Run the tool-calling LLM agent")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system-prompt text file")
    parser.add_argument("--output", required=True, help="File where the final answer will be written")
    parser.add_argument("--output_verbose", required=True, help="JSON file for reasoning & tool-call log")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="OpenAI chat model name")
    parser.add_argument("--api_key", default=None, help="OpenAI API key (can also be set in env var)")
    parser.add_argument("--api_base", default=None, help="Override OpenAI API base URL if using a proxy")
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # 1️⃣  Read system prompt
    # ------------------------------------------------------------------
    system_prompt = Path(args.system_prompt_file).read_text(encoding="utf-8")

    # ------------------------------------------------------------------
    # 2️⃣  Build & run agent
    # ------------------------------------------------------------------
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)

    result = agent.run(system_prompt)
    final_answer: str = result.output.strip()

    # ------------------------------------------------------------------
    # 3️⃣  Persist outputs (plain + verbose JSON)
    # ------------------------------------------------------------------
    Path(args.output).write_text(final_answer, encoding="utf-8")

    # Serialise messages – they may contain objects; fall back to str() if needed.
    messages_serialisable = []
    for m in result.messages:
        try:
            messages_serialisable.append(m.dict())  # type: ignore[attr-defined]
        except Exception:
            messages_serialisable.append(str(m))

    verbose_payload = {
        "answer": final_answer,
        "messages": messages_serialisable,
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
