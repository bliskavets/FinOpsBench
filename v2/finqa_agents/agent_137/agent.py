import argparse
import json
import os
from pathlib import Path
from typing import List, Tuple, Optional

# ---------------------------------------------------------------------------
# Optional import guard – the evaluation environment provides *smolagents*.
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _make_tool
except ImportError as exc:  # pragma: no cover – handled in eval environment
    raise ImportError(
        "The 'smolagents' package is required but not installed. "
        "Install it with `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific business-logic functions – imported from our tool layer.
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_aliases_for_year,
    resolve_alias_to_category,
    list_years_for_category,
    get_receivable_value,
    compute_ratio,
    list_asset_classes,
    get_top_n_receivables,
    convert_millions_to_billions,
)

###############################################################################
# smolagents TOOL WRAPPERS – every public function is decorated with @tool
###############################################################################


@_make_tool
def list_aliases_for_year_tool(year: int) -> List[str]:
    """Return all alias names for derivative categories recorded in *year*.

    Args:
        year: Fiscal year (e.g., 2016).

    Returns:
        A list of alias strings such as ["FX", "Rates", ...].
    """

    return list_aliases_for_year(year)


@_make_tool
def resolve_alias_to_category_tool(alias: str, year: int) -> str:
    """Resolve a year-specific *alias* to its canonical category name.

    Args:
        alias: Short alias (e.g., "FX").
        year: Fiscal year the alias applies to.

    Returns:
        The canonical derivative category name (e.g., "Foreign Exchange").
    """

    return resolve_alias_to_category(alias, year)


@_make_tool
def list_years_for_category_tool(category_name: str) -> List[int]:
    """List every year for which data exists for *category_name*.

    Args:
        category_name: Canonical category name (case-insensitive).

    Returns:
        A list of fiscal years sorted ascending.
    """

    return list_years_for_category(category_name)


@_make_tool
def get_receivable_value_tool(category_name: str, year: int, currency: str = "USD") -> float:
    """Fetch the net derivative receivable **value** for a category & year.

    Args:
        category_name: Canonical derivative category name.
        year: Fiscal year of interest (e.g., 2016).
        currency: ISO currency code to filter by (default "USD").

    Returns:
        The receivable amount in *millions* of the given currency.
    """

    return get_receivable_value(category_name, year, currency)


@_make_tool
def compute_ratio_tool(numerator: float, denominator: float, decimals: int = 2) -> float:
    """Compute *numerator / denominator* and round to ``decimals`` places.

    Args:
        numerator: Value in the numerator.
        denominator: Value in the denominator.
        decimals: Decimal places to round to (default 2).

    Returns:
        The rounded ratio.
    """

    return compute_ratio(numerator, denominator, decimals)


# --------------------------- OPTIONAL (exploratory) TOOLS ------------------


@_make_tool
def list_asset_classes_tool() -> List[str]:
    """Return every distinct asset-class bucket present in the dataset.

    Returns:
        List of asset-class strings.
    """

    return list_asset_classes()


@_make_tool
def get_top_n_receivables_tool(year: int, n: int = 5) -> List[Tuple[str, float]]:
    """Return the *n* categories with the highest receivables for *year*.

    Args:
        year: Fiscal year.
        n: Number of top entries to return (default 5).

    Returns:
        List of tuples ``(category_name, receivable_value_million)`` ordered by
        value descending.
    """

    return get_top_n_receivables(year, n)


@_make_tool
def convert_millions_to_billions_tool(amount_million: float, decimals: int = 3) -> float:
    """Convert a monetary amount from millions to billions.

    Args:
        amount_million: Amount expressed in millions.
        decimals: Decimal places for rounding (default 3).

    Returns:
        Amount expressed in billions, rounded accordingly.
    """

    return convert_millions_to_billions(amount_million, decimals)

###############################################################################
# Helper – assemble a ToolCallingAgent with our wrapped tools
###############################################################################

def _build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:  # type: ignore
    """Instantiate a *smolagents* ToolCallingAgent pre-wired with our tools."""

    tool_objects = [
        list_aliases_for_year_tool,
        resolve_alias_to_category_tool,
        list_years_for_category_tool,
        get_receivable_value_tool,
        compute_ratio_tool,
        # ---- exploratory extras ----
        list_asset_classes_tool,
        get_top_n_receivables_tool,
        convert_millions_to_billions_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tool_objects,
        model=model,
        max_steps=15,
        verbosity_level=0,  # reasoning captured separately
        return_full_result=True,
    )

###############################################################################
# CLI ENTRY-POINT
###############################################################################

def main() -> None:
    """Execute the agent with the supplied system prompt and persist outputs."""

    parser = argparse.ArgumentParser(description="Run the synthetic-finance QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file.")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat-model identifier to use.")
    parser.add_argument("--api_key", default=None, help="API key for the model provider.")
    parser.add_argument("--api_base", default=None, help="Base URL for API-compatible providers.")
    parser.add_argument("--output", required=True, help="Path where the agent's final answer will be written.")
    parser.add_argument(
        "--output_verbose",
        required=True,
        help="Path to a JSON file capturing the agent's reasoning & tool calls.",
    )
    args = parser.parse_args()

    # 1️⃣  Read system prompt
    system_prompt = Path(args.system_prompt_file).read_text().strip()

    # 2️⃣  Build & run agent
    agent = _build_agent(args.model_name, args.api_key, args.api_base)
    result = agent.run(system_prompt)

    final_answer: str = result.output.strip()

    # 3️⃣  Persist outputs
    Path(args.output).write_text(final_answer)

    verbose_payload = {
        "final_answer": final_answer,
        "messages": [
            m.model_dump() if hasattr(m, "model_dump") else str(m)  # type: ignore[attr-defined]
            for m in result.messages
        ],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()