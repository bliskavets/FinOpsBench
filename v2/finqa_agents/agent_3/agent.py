import argparse
import json
from pathlib import Path
from typing import Any, Dict, List, Optional

# ---------------------------------------------------------------------------
# Third-party dependency (smolagents)
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.tools import tool  # decorator that exposes a fn as JSON-schema tool
    from smolagents.models import OpenAIModel
except ImportError as exc:  # pragma: no cover – the evaluation harness must provide smolagents
    raise ImportError(
        "The 'smolagents' package is required to run this script.\n"
        "Install it with  pip install smolagents  before execution."
    ) from exc

# ---------------------------------------------------------------------------
# Ensure the augmented SQLite DB exists so that the tool layer can access it
# ---------------------------------------------------------------------------
import synthetic_db_generator_augmented
from pathlib import Path as _P

AUG_DB_PATH = _P("synthetic_database_augmented.db")
if not AUG_DB_PATH.exists():
    synthetic_db_generator_augmented.create_db(AUG_DB_PATH)

# ---------------------------------------------------------------------------
# Domain-specific helper functions (tools) – imported from tools_augmented.py
# ---------------------------------------------------------------------------
from tools_augmented import (
    get_balance_for_category_on_date,
    get_total_cash_and_investments,
    list_categories_by_classification,
    calculate_percentage,
    sum_balances_for_classification,
    get_report_metadata,
    get_balance_growth,
)

# ---------------------------------------------------------------------------
# Wrap helpers with @tool so the LLM can invoke them via function calls
# ---------------------------------------------------------------------------

@tool
def get_balance_for_category_on_date_tool(category_name: str, date_iso: str) -> float:
    """Return the balance (USD millions) for *category_name* on *date_iso*.

    Args:
        category_name: Exact category text, e.g. "available-for-sale investments".
        date_iso: Statement date in ISO format YYYY-MM-DD, e.g. "2012-12-29".
    """
    return get_balance_for_category_on_date(category_name, date_iso)


@tool
def get_total_cash_and_investments_tool(date_iso: str) -> float:
    """Return the Total Cash & Investments figure for *date_iso*.

    Args:
        date_iso: Statement date in ISO format YYYY-MM-DD.
    """
    return get_total_cash_and_investments(date_iso)


@tool
def list_categories_by_classification_tool(classification: str = "asset") -> List[str]:
    """List all categories that fall under the specified *classification* bucket.

    Args:
        classification: High-level bucket such as "asset" or "liability".
    """
    return list_categories_by_classification(classification)


@tool
def calculate_percentage_tool(part: float, whole: float, round_to_int: bool = True) -> str:
    """Compute part / whole × 100 and format as a percentage string.

    Args:
        part: Numerator value.
        whole: Denominator value (must be non-zero).
        round_to_int: If True, round to the nearest integer before formatting.
    """
    return calculate_percentage(part, whole, round_to_int=round_to_int)


@tool
def sum_balances_for_classification_tool(date_iso: str, classification: str = "asset") -> float:
    """Aggregate balances for *classification* on *date_iso*.

    Args:
        date_iso: Statement date in ISO format YYYY-MM-DD.
        classification: Classification bucket to aggregate (default "asset").
    """
    return sum_balances_for_classification(date_iso, classification)


@tool
def get_report_metadata_tool(date_iso: str) -> tuple[int, int]:
    """Return (fiscal_year, quarter) for the specified statement date.

    Args:
        date_iso: Statement date in ISO format YYYY-MM-DD.
    """
    return get_report_metadata(date_iso)


@tool
def get_balance_growth_tool(category_name: str, start_date: str, end_date: str) -> str:
    """Compute percentage growth for *category_name* between two dates.

    Args:
        category_name: Category to analyse.
        start_date: Start date in ISO format YYYY-MM-DD.
        end_date: End date in ISO format YYYY-MM-DD.
    """
    return get_balance_growth(category_name, start_date, end_date)


TOOLS = [
    get_balance_for_category_on_date_tool,
    get_total_cash_and_investments_tool,
    list_categories_by_classification_tool,
    calculate_percentage_tool,
    sum_balances_for_classification_tool,
    get_report_metadata_tool,
    get_balance_growth_tool,
]

# ---------------------------------------------------------------------------
# Utility: build a ToolCallingAgent
# ---------------------------------------------------------------------------

def build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Return a ToolCallingAgent wired to our financial-domain tools."""

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    agent = ToolCallingAgent(
        tools=TOOLS,
        model=model,
        max_steps=12,  # enough room for exploration
        return_full_result=True,
    )
    return agent

# ---------------------------------------------------------------------------
# Helper – make ChatMessage objects JSON-serialisable for the verbose log
# ---------------------------------------------------------------------------

def _serialise_message(msg: Any) -> Dict[str, Any]:
    """Convert a ChatMessage (or any object) into a JSON-serialisable dict."""
    if hasattr(msg, "model_dump"):
        # pydantic v2 compatible – returns ordinary python dict
        return msg.model_dump()
    # Fall back to str representation if unknown type
    return {"repr": str(msg)}

# ---------------------------------------------------------------------------
# CLI entry-point – run the agent and capture outputs
# ---------------------------------------------------------------------------

def main() -> None:
    parser = argparse.ArgumentParser(description="Run the financial analysis agent (smolagents).")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file.")
    parser.add_argument("--model_name", required=True, help="Model name (e.g. gpt-4o).")
    parser.add_argument("--api_key", required=True, help="API key for the LLM provider.")
    parser.add_argument("--api_base", default=None, help="Optional custom API base URL.")
    parser.add_argument("--output", required=True, help="File where the agent's final answer will be written.")
    parser.add_argument("--output_verbose", required=True, help="JSON file capturing the agent's reasoning trace.")
    args = parser.parse_args()

    # 1️⃣  Load system prompt
    system_prompt = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build agent
    agent = build_agent(args.model_name, args.api_key, args.api_base)

    # 3️⃣  Run agent conversation
    result = agent.run(system_prompt)
    final_answer = result.output.strip()

    # 4️⃣  Persist plain answer
    Path(args.output).write_text(final_answer)

    # 5️⃣  Serialise messages safely for JSON logging
    serialised_messages: List[Dict[str, Any]] = [_serialise_message(m) for m in result.messages]
    verbose_payload: Dict[str, Any] = {
        "final_answer": final_answer,
        "messages": serialised_messages,
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
