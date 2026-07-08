import argparse
import json
from pathlib import Path
from typing import List, Dict, Tuple, Optional

# ---------------------------------------------------------------------------
# External dependency: smolagents
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool
except ImportError as exc:  # pragma: no cover – package provided in eval env
    raise ImportError(
        "The 'smolagents' package must be installed in the execution "
        "environment.  Install it with `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific python functions (imported from our augmented toolset)
# ---------------------------------------------------------------------------
from tools_augmented import (
    get_category_id,
    get_total_amount_for_category_id,
    get_total_amount,
    list_term_buckets_for_category,
    compute_percentage_part_of_total,
    list_all_obligation_categories,
    get_market_risk_metrics_for_date,
    get_today_market_risk_snapshot,
)

# ---------------------------------------------------------------------------
# Thin wrappers that expose each python function as a *smolagents* Tool.
# Each wrapper MUST have a fully-specified docstring (title + Args / Returns)
# so that smolagents can auto-generate a JSON schema for tool calling.
# ---------------------------------------------------------------------------

@tool
def get_category_id_tool(category_name: str) -> int:
    """Return the internal numeric identifier of a contractual-obligation category.

    Args:
        category_name: Exact name of the obligation category (e.g. "long-term debt").

    Returns:
        Integer surrogate key stored in ``obligation_categories.id`` corresponding
        to *category_name*.
    """
    return get_category_id(category_name)


@tool
def get_total_amount_for_category_id_tool(category_id: int) -> float:
    """Fetch the *total_amount* (in millions USD) for a given `category_id`.

    Args:
        category_id: Identifier obtained via ``get_category_id``.

    Returns:
        The amount (in millions of dollars) from ``obligations_summary`` that
        corresponds to the supplied *category_id*.
    """
    return get_total_amount_for_category_id(category_id)


@tool
def get_total_amount_tool(category_name: str) -> float:
    """Return the total obligation amount (millions USD) for `category_name`.

    Args:
        category_name: Name of the obligation category whose total is requested.

    Returns:
        Total amount (in millions of USD) recorded for *category_name*.
    """
    return get_total_amount(category_name)


@tool
def list_term_buckets_for_category_tool(category_name: str) -> Dict[str, float]:
    """Return the maturity-bucket breakdown for an obligation category.

    Args:
        category_name: Obligation category whose bucketed amounts are desired.

    Returns:
        Mapping ``{term_bucket: amount_in_millions}`` representing the split of
        the category's total across maturity buckets.
    """
    return list_term_buckets_for_category(category_name)


@tool
def compute_percentage_part_of_total_tool(part: float, total: float) -> str:
    """Compute what percentage `part` represents of `total`.

    Args:
        part: Numerator value (e.g. long-term debt amount).
        total: Denominator value (e.g. grand total of obligations).

    Returns:
        A string with one decimal place followed by the percent sign – for
        example ``"71.9%"``.
    """
    return compute_percentage_part_of_total(part, total)


# ---------------------------- Supplementary / noise tools -------------------

@tool
def list_all_obligation_categories_tool() -> List[str]:
    """List every contractual-obligation category in the database.

    Returns:
        A list of category names sorted alphabetically.
    """
    return list_all_obligation_categories()


@tool
def get_market_risk_metrics_for_date_tool(target_date: str) -> List[Tuple[str, float]]:
    """Return market-risk metrics recorded on a specific date.

    Args:
        target_date: ISO formatted date string (YYYY-MM-DD).

    Returns:
        List of tuples ``(metric_name, metric_value)``. Provided mainly as
        distraction – not needed for the contractual-obligations task.
    """
    return get_market_risk_metrics_for_date(target_date)


@tool
def get_today_market_risk_snapshot_tool() -> List[Tuple[str, float]]:
    """Return the most recent snapshot of market-risk metrics (noise data).

    Returns:
        List of tuples ``(metric_name, metric_value)`` captured for *today*.
    """
    return get_today_market_risk_snapshot()


# ---------------------------------------------------------------------------
# Helper: build the ToolCallingAgent with all wrappers wired in
# ---------------------------------------------------------------------------

def build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Instantiate and return a `ToolCallingAgent` wired to our tool set.

    Args:
        model_name: The chat-model identifier (e.g. ``"gpt-3.5-turbo-0613"``).
        api_key:    API key for the model provider, if required.
        api_base:   Alternate base URL for the provider, if desired.

    Returns:
        Configured ``ToolCallingAgent`` ready for execution.
    """

    tools = [
        get_category_id_tool,
        get_total_amount_for_category_id_tool,
        get_total_amount_tool,
        list_term_buckets_for_category_tool,
        compute_percentage_part_of_total_tool,
        list_all_obligation_categories_tool,
        get_market_risk_metrics_for_date_tool,
        get_today_market_risk_snapshot_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tools,
        model=model,
        max_steps=12,
        verbosity_level=20,
        return_full_result=True,
    )


# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------

def main() -> None:
    """Run the financial-analysis agent and persist its answer & trace."""

    parser = argparse.ArgumentParser(description="Run the contractual-obligations QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file")
    parser.add_argument("--output", required=True, help="File where the agent's final answer will be written")
    parser.add_argument("--output_verbose", required=True, help="JSON file capturing the agent's reasoning & tool calls")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat-model identifier")
    parser.add_argument("--api_key", default=None, help="API key for the model provider (if required)")
    parser.add_argument("--api_base", default=None, help="Alternate base URL for the API (optional)")
    args = parser.parse_args()

    # 1️⃣  Read the system prompt -------------------------------------------------------------
    system_prompt = Path(args.system_prompt_file).read_text(encoding="utf-8")

    # 2️⃣  Build & execute the agent -----------------------------------------------------------
    agent = build_agent(args.model_name, args.api_key, args.api_base)
    agent_result = agent.run(system_prompt)

    final_answer: str = agent_result.output.strip()

    # 3️⃣  Persist outputs --------------------------------------------------------------------
    Path(args.output).write_text(final_answer)

    # Prepare a JSON-serialisable structure of the messages
    verbose_payload = {
        "answer": final_answer,
        "messages": [
            m.model_dump() if hasattr(m, "model_dump") else str(m)  # type: ignore[attr-defined]
            for m in agent_result.messages
        ],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
