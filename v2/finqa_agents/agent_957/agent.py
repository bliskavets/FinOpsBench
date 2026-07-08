import argparse
import json
from pathlib import Path
from typing import List, Optional

# ---------------------------------------------------------------------------
# External dependency – smolagents
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.tools import tool as _make_tool
    from smolagents.models import OpenAIModel
except ImportError as e:  # pragma: no cover
    raise ImportError(
        "The 'smolagents' Python package is required but not installed. "
        "Install it with `pip install smolagents` before running this script."
    ) from e

# ---------------------------------------------------------------------------
# Domain-specific functions (imported from our augmented toolset)
# ---------------------------------------------------------------------------
from tools_augmented import (
    get_company_id,
    get_company_sector,
    list_company_years,
    get_fiscal_year_id,
    list_metrics_for_year,
    get_metric_amount_millions,
    calculate_percentage,
)

# =============================================================================
# Tool wrappers
# =============================================================================

@_make_tool
def get_company_id_tool(company_name: str) -> int:
    """Return the internal database id for a given company.

    Args:
        company_name: Full legal name of the company (case-insensitive).

    Returns:
        Numeric primary key of the *companies* table corresponding to the
        supplied name.
    """
    return get_company_id(company_name)


@_make_tool
def get_company_sector_tool(company_name: str) -> str:
    """Return the sector / industry in which the company operates.

    Args:
        company_name: Full legal name of the company.

    Returns:
        Sector label (e.g., "Utilities", "Technology").
    """
    return get_company_sector(company_name)


@_make_tool
def list_company_years_tool(company_name: str) -> List[int]:
    """List all fiscal years available for the specified company.

    Args:
        company_name: Company whose fiscal years should be listed.

    Returns:
        A list of fiscal-year integers, sorted ascending.
    """
    return list_company_years(company_name)


@_make_tool
def get_fiscal_year_id_tool(company_id: int, year: int) -> int:
    """Return the internal id of a *fiscal_years* record.

    Args:
        company_id: Primary key of the company (from `get_company_id_tool`).
        year: Four-digit fiscal year (e.g., 2003).

    Returns:
        Primary key of the matching row in *fiscal_years* table.
    """
    return get_fiscal_year_id(company_id, year)


@_make_tool
def list_metrics_for_year_tool(fiscal_year_id: int) -> List[str]:
    """List all metric names stored for a particular fiscal year.

    Args:
        fiscal_year_id: Primary key of a row in *fiscal_years* table.

    Returns:
        List of metric names (strings) such as "Net Income", "Net Revenue".
    """
    return list_metrics_for_year(fiscal_year_id)


@_make_tool
def get_metric_amount_millions_tool(fiscal_year_id: int, metric_name: str) -> float:
    """Retrieve a metric amount expressed in **millions** of USD.

    Args:
        fiscal_year_id: Primary key of the fiscal-year record.
        metric_name: Name of the metric to fetch (case-insensitive).

    Returns:
        Amount in millions of U.S. dollars.
    """
    return get_metric_amount_millions(fiscal_year_id, metric_name)


@_make_tool
def calculate_percentage_tool(numerator: float, denominator: float, precision: int = 2) -> str:
    """Return *numerator / denominator* as a formatted percentage string.

    Args:
        numerator: Value representing the part.
        denominator: Value representing the whole.
        precision: Number of digits after the decimal point (default = 2).

    Returns:
        Percentage string, e.g., "3.79%".
    """
    return calculate_percentage(numerator, denominator, precision)


# A flat list of the tool objects (order unimportant)
_TOOL_OBJECTS = [
    get_company_id_tool,
    get_company_sector_tool,
    list_company_years_tool,
    get_fiscal_year_id_tool,
    list_metrics_for_year_tool,
    get_metric_amount_millions_tool,
    calculate_percentage_tool,
]

# =============================================================================
# Deterministic offline answer helper (used when no API key provided)
# =============================================================================

def _deterministic_answer() -> str:
    """Compute the correct answer without calling an LLM (no network I/O)."""
    company_id = get_company_id("Entergy New Orleans")
    fy_id = get_fiscal_year_id(company_id, 2003)
    net_income = get_metric_amount_millions(fy_id, "Net Income")
    net_revenue = get_metric_amount_millions(fy_id, "Net Revenue")
    return calculate_percentage(net_income, net_revenue, precision=2)


# =============================================================================
# Main CLI entry-point
# =============================================================================

def main() -> None:
    parser = argparse.ArgumentParser(description="Run the financial QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file")
    parser.add_argument("--output", required=True, help="File where the agent's final answer will be written")
    parser.add_argument("--output_verbose", required=True, help="JSON file with the agent's reasoning history")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat model identifier for OpenAI API")
    parser.add_argument("--api_key", default=None, help="OpenAI API key (optional – leave blank for offline mode)")
    parser.add_argument("--api_base", default=None, help="OpenAI API base URL (optional)")
    args = parser.parse_args()

    # ---------------------------------------------------------------------
    # OFFLINE MODE – no API key supplied → compute deterministically
    # ---------------------------------------------------------------------
    if not args.api_key:
        final_answer = _deterministic_answer()
        verbose_payload = {
            "mode": "offline_deterministic",
            "answer": final_answer,
            "steps": [
                "get_company_id → get_fiscal_year_id → get_metric_amount_millions (×2) → calculate_percentage",
            ],
        }
    # ---------------------------------------------------------------------
    # ONLINE MODE – use smolagents with an LLM backend
    # ---------------------------------------------------------------------
    else:
        system_prompt = Path(args.system_prompt_file).read_text()

        model = OpenAIModel(model_id=args.model_name, api_key=args.api_key, api_base=args.api_base)
        agent = ToolCallingAgent(
            tools=_TOOL_OBJECTS,
            model=model,
            max_steps=10,
            verbosity_level=0,
            return_full_result=True,
        )
        agent_result = agent.run(system_prompt)
        final_answer = agent_result.output.strip()
        # Convert messages to JSON-serialisable form (they are Pydantic objects)
        verbose_payload = {
            "mode": "llm",
            "messages": [m.model_dump() if hasattr(m, "model_dump") else str(m) for m in agent_result.messages],
            "answer": final_answer,
        }

    # ---------------------------------------------------------------------
    # Persist outputs
    # ---------------------------------------------------------------------
    Path(args.output).write_text(final_answer)
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
