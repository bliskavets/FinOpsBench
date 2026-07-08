import argparse
import json
from pathlib import Path
from typing import List, Dict, Any, Optional, Union

# ---------------------------------------------------------------------------
# Third-party dependency – provided by the evaluation environment
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _make_tool
except ImportError as exc:  # pragma: no cover – the eval env must supply smolagents
    raise ImportError(
        "The 'smolagents' package is required for agent execution. "
        "Install via `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific functions imported from our augmented toolset
# ---------------------------------------------------------------------------
from tools_augmented import (
    resolve_asset_category,
    list_fiscal_years,
    get_securitization_amount,
    add_numbers,
    get_default_rate,             # distraction – not needed for the gold answer
    list_collateralised_trades,   # distraction – not needed for the gold answer
)

###############################################################################
# 1️⃣  W r a p   t h e   p y t h o n   f u n c t i o n s   a s   L L M  t o o l s
###############################################################################

@_make_tool
def resolve_asset_category_tool(name_or_alias: str) -> str:
    """Return the canonical asset-category name for *name_or_alias*.

    Args:
        name_or_alias: Any recognised alias or canonical asset-category label
            (case-insensitive), e.g. "commercial mortgages", "CMBS".

    Returns:
        The canonical asset-category name exactly as stored in the database.
    """
    return resolve_asset_category(name_or_alias)


@_make_tool
def list_fiscal_years_tool(category_identifier: str) -> List[int]:
    """List all fiscal years that have securitisation data for the asset class.

    Args:
        category_identifier: Alias or canonical name of the asset class whose
            securitisation history you want to inspect.

    Returns:
        A list of fiscal-year integers in ascending order.
    """
    return list_fiscal_years(category_identifier)


@_make_tool
def get_securitization_amount_tool(category_identifier: str, fiscal_year: int) -> int:
    """Return the securitised amount (in millions) for the given inputs.

    Args:
        category_identifier: Alias or canonical name of the asset class.
        fiscal_year: Four-digit fiscal year (e.g., 2013).

    Returns:
        The amount securitised in *millions* of the reporting currency.
    """
    return get_securitization_amount(category_identifier, fiscal_year)


@_make_tool
def add_numbers_tool(numbers: List[Union[int, float]]) -> Union[int, float]:
    """Return the arithmetic sum of *numbers*.

    Args:
        numbers: List of numeric values (ints or floats) to add together.

    Returns:
        The sum of the supplied numbers, preserving float/int type where
        appropriate.
    """
    return add_numbers(numbers)

# ---------------------------------------------------------------------------
# Extra / distraction tools – exposed intentionally but not needed to solve
# the target question.  They *must* still have proper return-type hints so that
# smolagents can introspect them.
# ---------------------------------------------------------------------------

@_make_tool
def get_default_rate_tool(category_identifier: str, fiscal_year: int) -> float:
    """Return the default-rate percentage for the specified asset & year.

    Args:
        category_identifier: Asset class alias or canonical name.
        fiscal_year: Four-digit fiscal year.
    """
    return get_default_rate(category_identifier, fiscal_year)


@_make_tool
def list_collateralised_trades_tool(category_identifier: str, limit: int = 10) -> List[Dict[str, Any]]:
    """Return sample collateralised trades (decoy tool).

    Args:
        category_identifier: Asset class alias or canonical name.
        limit: Maximum number of sample trades to return.

    Returns:
        A list of dictionaries, each representing one trade. This information
        is *not* required for the target question but is provided as
        environmental noise.
    """
    return list_collateralised_trades(category_identifier, limit)

###############################################################################
# 2️⃣   B u i l d   t h e   a g e n t
###############################################################################

def build_agent(
    model_name: str,
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> ToolCallingAgent:
    """Construct and return a ToolCallingAgent wired to our tools.

    Args:
        model_name: Name/ID of the chat model (e.g., "gpt-3.5-turbo-0613").
        api_key:    Optional API key for the model provider.
        api_base:   Optional alternate base URL for the model provider.
    """

    tools = [
        resolve_asset_category_tool,
        list_fiscal_years_tool,
        get_securitization_amount_tool,
        add_numbers_tool,
        # Decoy tools
        get_default_rate_tool,
        list_collateralised_trades_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tools,
        model=model,
        max_steps=10,
        verbosity_level=1,
        return_full_result=True,
    )

###############################################################################
# 3️⃣   C L I   e n t r y-p o i n t
###############################################################################

def main() -> None:  # pragma: no cover
    """Run the LLM-powered agent and persist its answer & reasoning trace."""

    parser = argparse.ArgumentParser(description="Run the finance QA agent.")
    parser.add_argument("--system_prompt_file", required=True)
    parser.add_argument("--output", required=True, help="File to write the final answer")
    parser.add_argument(
        "--output_verbose",
        required=True,
        help="JSON file to store the agent's full reasoning & tool-call trace",
    )
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613")
    parser.add_argument("--api_key", default=None)
    parser.add_argument("--api_base", default=None)
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # 1️⃣  Load system prompt
    # ------------------------------------------------------------------
    system_prompt = Path(args.system_prompt_file).read_text()

    # ------------------------------------------------------------------
    # 2️⃣  Instantiate and run the agent
    # ------------------------------------------------------------------
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    result = agent.run(system_prompt)

    # ------------------------------------------------------------------
    # 3️⃣  Persist outputs
    # ------------------------------------------------------------------
    Path(args.output).write_text(str(result.output).strip())

    trace_payload = {
        "output": result.output,
        "messages": [
            m.model_dump() if hasattr(m, "model_dump") else str(m) for m in result.messages
        ],
    }
    Path(args.output_verbose).write_text(json.dumps(trace_payload, indent=2))


if __name__ == "__main__":
    main()
