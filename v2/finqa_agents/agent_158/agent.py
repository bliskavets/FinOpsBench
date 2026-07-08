import argparse
import json
from pathlib import Path
from typing import List, Dict, Any, Optional

# ---------------------------------------------------------------------------
# smolagents runtime dependency (present in the evaluation environment)
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent, Tool  # type: ignore
    from smolagents.models import OpenAIModel  # type: ignore
    from smolagents.tools import tool as _make_tool  # type: ignore
except ImportError as exc:  # pragma: no cover – the package *must* exist when evaluated
    raise ImportError(
        "The 'smolagents' package is required. Install it via\n    pip install smolagents"
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific helper functions (wrapping our DB abstractions)
# ---------------------------------------------------------------------------
from tools_augmented import (
    find_entity_id,
    get_entity_sector,
    get_financial_statement_id,
    list_statement_dates,
    get_line_item_amount_million,
    list_line_items,
    compute_debt_to_asset_ratio,
    list_supported_currencies,
    get_fx_rate,
)

# ---------------------------------------------------------------------------
# Wrap each helper into a smolagents-compatible *Tool*
# ---------------------------------------------------------------------------


@_make_tool
def find_entity_id_tool(legal_name: str) -> int:
    """Return the internal numeric identifier for a legal entity.

    Args:
        legal_name: Exact legal name of the entity (e.g. "Juniperus").

    Returns:
        Primary-key integer identifying the entity in the database.
    """
    return find_entity_id(legal_name)


@_make_tool
def get_entity_sector_tool(legal_name: str) -> str:
    """Return the business sector in which an entity operates.

    Args:
        legal_name: Exact legal name of the entity.

    Returns:
        Sector name (e.g. "Reinsurance", "Technology").
    """
    return get_entity_sector(legal_name)


@_make_tool
def get_financial_statement_id_tool(entity_id: int, statement_date: str) -> int:
    """Obtain the statement header id for a given entity on a specific date.

    Args:
        entity_id: Numeric identifier of the entity.
        statement_date: Statement date expressed as YYYY-MM-DD.

    Returns:
        Primary-key id of the requested financial statement.
    """
    return get_financial_statement_id(entity_id, statement_date)


@_make_tool
def list_statement_dates_tool(entity_id: int) -> List[str]:  # type: ignore[valid-type]
    """List all statement dates available for an entity.

    Args:
        entity_id: Numeric identifier of the entity.

    Returns:
        List of ISO formatted statement dates sorted ascending.
    """
    return list_statement_dates(entity_id)


@_make_tool
def get_line_item_amount_million_tool(statement_id: int, item_name: str) -> float:
    """Fetch a line-item amount (in millions of USD) from a statement.

    Args:
        statement_id: Financial statement header id.
        item_name: Case-insensitive line-item name (e.g. "Total Assets").

    Returns:
        Numeric amount expressed in millions of USD.
    """
    return get_line_item_amount_million(statement_id, item_name)


@_make_tool
def list_line_items_tool(statement_id: int) -> Dict[str, float]:  # type: ignore[valid-type]
    """Return a mapping of every line-item contained in a statement.

    Args:
        statement_id: Financial statement header id.

    Returns:
        Dictionary mapping *item_name* -> *amount_million*.
    """
    return list_line_items(statement_id)


@_make_tool
def compute_debt_to_asset_ratio_tool(
    total_liabilities: float, total_assets: float, precision: int = 2
) -> float:
    """Compute a debt-to-asset ratio rounded to *precision* decimals.

    Args:
        total_liabilities: Combined liabilities (same units as *total_assets*).
        total_assets: Combined assets.
        precision: Decimal places to round to (default 2).

    Returns:
        Debt-to-asset ratio rounded to *precision*.
    """
    return compute_debt_to_asset_ratio(total_liabilities, total_assets, precision)


# --- Distraction / optional tools ----------------------------------------------------


@_make_tool
def list_supported_currencies_tool() -> List[str]:  # type: ignore[valid-type]
    """List ISO currency codes present in the FX table (decoy tool)."""
    return list_supported_currencies()


@_make_tool
def get_fx_rate_tool(fx_date: str, ccy: str) -> float:
    """Return an FX spot rate for a given currency and date (decoy tool).

    Args:
        fx_date: ISO date string (YYYY-MM-DD).
        ccy: ISO currency code (e.g. "USD").

    Returns:
        FX rate (float).
    """
    return get_fx_rate(fx_date, ccy)


# ---------------------------------------------------------------------------
# Helper: build a ToolCallingAgent wired with our tool objects
# ---------------------------------------------------------------------------

def _build_agent(
    model_name: str,
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> ToolCallingAgent:
    """Instantiate and return a ToolCallingAgent.

    Args:
        model_name: The chat-model identifier (e.g. "gpt-3.5-turbo-0613").
        api_key: Provider API key.
        api_base: Optional custom API base URL.
    """

    tool_objects: List[Tool] = [
        find_entity_id_tool,
        get_entity_sector_tool,
        get_financial_statement_id_tool,
        list_statement_dates_tool,
        get_line_item_amount_million_tool,
        list_line_items_tool,
        compute_debt_to_asset_ratio_tool,
        list_supported_currencies_tool,  # decoy
        get_fx_rate_tool,                 # decoy
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    agent = ToolCallingAgent(
        tools=tool_objects,
        model=model,
        max_steps=12,
        verbosity_level=10,
        return_full_result=True,
    )
    return agent


# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------

def main() -> None:  # noqa: D401 – simple CLI
    """Run the tool-calling agent on the supplied prompt and persist outputs."""

    parser = argparse.ArgumentParser(description="Run the financial QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat model to use")
    parser.add_argument("--api_key", default=None, help="API key for the model provider")
    parser.add_argument("--api_base", default=None, help="Optional custom API base URL")
    parser.add_argument("--output", required=True, help="File that will receive the agent's final answer")
    parser.add_argument("--output_verbose", required=True, help="JSON file capturing full agent trace")
    args = parser.parse_args()

    # 1️⃣  Read system prompt
    system_prompt = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build & run agent
    agent = _build_agent(args.model_name, args.api_key, args.api_base)
    result = agent.run(system_prompt)

    final_answer: str = result.output.strip()

    # 3️⃣  Persist outputs
    Path(args.output).write_text(final_answer)

    # Safely serialise the full result (may contain non-jsonable objects)
    verbose_payload: Dict[str, Any] = {
        "final_answer": final_answer,
        "result": result.model_dump() if hasattr(result, "model_dump") else str(result),
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2, default=str))


if __name__ == "__main__":
    main()
