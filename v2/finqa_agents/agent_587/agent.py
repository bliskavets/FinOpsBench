import argparse
import json
from pathlib import Path
from typing import List, Optional

from smolagents import ToolCallingAgent
from smolagents.models import OpenAIModel
from smolagents.tools import tool as make_tool

# ---------------------------------------------------------------------------
# Domain-specific helper functions imported from our *augmented* toolset
# ---------------------------------------------------------------------------
from tools_augmented import (
    get_year_id,
    list_available_balance_metrics,
    get_balance_amount,
    list_liability_types,
    get_liability_amount,
    get_share_repurchase_cost,
    get_random_noise_metric,
)

###############################################################################
# Helper → tool wrappers (doc-strings MUST follow Google-style so that the
# ``smolagents`` JSON-schema parser can extract argument descriptions).
###############################################################################

@make_tool
def get_year_id_tool(calendar_year: int) -> int:
    """Convert calendar year to the internal *year_id* surrogate key.

    Args:
        calendar_year (int): Four-digit calendar year (e.g. 2015).

    Returns:
        int: Surrogate ``year_id`` used by fact tables.
    """
    return get_year_id(calendar_year)


@make_tool
def list_available_balance_metrics_tool(year_id: int) -> List[str]:
    """List reconciliation metrics available for ``year_id``.

    Args:
        year_id (int): Surrogate key obtained via ``get_year_id_tool``.

    Returns:
        List[str]: Sorted metric names (e.g. ["balance_dec31", "settlements" …]).
    """
    return list_available_balance_metrics(year_id)


@make_tool
def get_balance_amount_tool(year_id: int, metric: str) -> int:
    """Fetch the amount (millions USD) for a given balance *metric*.

    Args:
        year_id (int): Surrogate key referencing the fiscal year.
        metric (str): Metric name such as ``"balance_dec31"``.

    Returns:
        int: Amount in **millions** of U.S. dollars.
    """
    return get_balance_amount(year_id, metric)


@make_tool
def list_liability_types_tool(year_id: int) -> List[str]:
    """Return liability categories recorded for the specified ``year_id``.

    Args:
        year_id (int): Surrogate key from ``get_year_id_tool``.

    Returns:
        List[str]: Liability categories (e.g. ["effective_tax_rate_impact", "total_liability"].)
    """
    return list_liability_types(year_id)


@make_tool
def get_liability_amount_tool(year_id: int, liability_type: str) -> int:
    """Retrieve liability figure (millions USD) for a category.

    Args:
        year_id (int): Surrogate year identifier.
        liability_type (str): Category name returned by ``list_liability_types_tool``.

    Returns:
        int: Liability amount in millions of U.S. dollars.
    """
    return get_liability_amount(year_id, liability_type)


# ---------------------------------------------------------------------------
# Distraction / noise tools – not needed for the optimal solution
# ---------------------------------------------------------------------------

@make_tool
def get_share_repurchase_cost_tool(calendar_year: int) -> Optional[float]:
    """Return total share-repurchase cost for ``calendar_year`` (decoy).

    Args:
        calendar_year (int): Fiscal year (e.g. 2015).

    Returns:
        Optional[float]: Cost in millions of USD or ``None`` if absent.
    """
    return get_share_repurchase_cost(calendar_year)


@make_tool
def get_random_noise_metric_tool(year_id: int, metric: str) -> Optional[float]:
    """Return an arbitrary noise value – analytically irrelevant.

    Args:
        year_id (int): Surrogate key of the year.
        metric (str): Noise metric identifier (e.g. "alpha").

    Returns:
        Optional[float]: Numeric noise value or ``None``.
    """
    return get_random_noise_metric(year_id, metric)


# ---------------------------------------------------------------------------
# Factory function – build the ToolCallingAgent
# ---------------------------------------------------------------------------

def build_agent(
    model_name: str = "gpt-3.5-turbo-0613",
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> ToolCallingAgent:
    """Instantiate and return a fully-configured ``ToolCallingAgent``.

    Args:
        model_name (str): Chat-model identifier.
        api_key (str, optional): Provider API key.
        api_base (str, optional): Alternate base URL.

    Returns:
        ToolCallingAgent: Ready-to-run agent wired to finance tools.
    """

    tools = [
        get_year_id_tool,
        list_available_balance_metrics_tool,
        get_balance_amount_tool,
        list_liability_types_tool,
        get_liability_amount_tool,
        get_share_repurchase_cost_tool,
        get_random_noise_metric_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tools,
        model=model,
        max_steps=12,
        verbosity_level=1,
        return_full_result=True,
    )


# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------


def main() -> None:
    """Run the agent with the supplied system prompt and persist outputs."""

    parser = argparse.ArgumentParser(description="Execute the UTR-difference agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to system-prompt text file")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat-model identifier")
    parser.add_argument("--api_key", default=None, help="Provider API key (optional)")
    parser.add_argument("--api_base", default=None, help="Provider base URL (optional)")
    parser.add_argument("--output", required=True, help="File where the final answer will be written")
    parser.add_argument("--output_verbose", required=True, help="JSON file capturing reasoning & tool trace")
    args = parser.parse_args()

    # 1️⃣  Load prompt
    system_prompt = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build & run agent
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    result = agent.run(system_prompt)

    final_answer = result.output.strip() if hasattr(result, "output") else str(result).strip()
    verbose_payload = {
        "messages": [str(m) for m in getattr(result, "messages", [])],
        "output": final_answer,
    }

    # 3️⃣  Persist outputs
    Path(args.output).write_text(final_answer)
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()