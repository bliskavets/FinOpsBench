import argparse
import json
from pathlib import Path
from typing import List, Optional, Tuple

# ---------------------------------------------------------------------------
# External dependency – smolagents
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _tool
except ImportError as exc:  # pragma: no cover – smolagents expected in eval env
    raise ImportError(
        "The 'smolagents' package is required but not installed.\n"
        "Install it with `pip install smolagents` before running this script."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific helpers (imported from our augmented tool-set)
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_obligation_categories,
    get_category_id,
    get_total_amount_by_category_id,
    get_global_financial_metric,
    get_fx_rate,  # distraction
    get_obligation_breakdown_by_period,  # distraction
)

###############################################################################
# smolagents-compatible wrappers – every function MUST have an explicit        #
# return-type annotation or the decorator will raise the parsing exception     #
# we just hit in the previous run.                                             #
###############################################################################


@_tool
def list_obligation_categories_tool(include_total: bool = False) -> List[str]:
    """Return the obligation category names.

    Args:
        include_total: If **True** the special aggregate row named ``total`` is
            included in the returned list.  When **False** (default) that row
            is omitted so the caller sees only the discrete obligation
            buckets (e.g. ``purchase_obligations``).

    Returns:
        A **sorted** list of obligation category names.
    """
    return list_obligation_categories(include_total=include_total)


@_tool
def get_category_id_tool(category_name: str) -> Optional[int]:  # type: ignore[valid-type]
    """Translate a category name into its internal numeric identifier.

    Args:
        category_name: Exact category label as returned by
            ``list_obligation_categories_tool`` – for example
            ``"purchase_obligations"``.

    Returns:
        The integer *id* used as a foreign-key inside the database, or ``None``
        if the name is unknown.
    """
    return get_category_id(category_name)


@_tool
def get_total_amount_by_category_id_tool(category_id: int) -> Optional[float]:  # type: ignore[valid-type]
    """Return the total contractual-obligation amount for a given category.

    Args:
        category_id: Internal numeric id as obtained from
            ``get_category_id_tool``.

    Returns:
        Total obligation amount (*millions of USD*) for that category, or
        ``None`` if the id is not valid.
    """
    return get_total_amount_by_category_id(category_id)


@_tool
def get_global_financial_metric_tool(metric_name: str) -> Optional[float]:  # type: ignore[valid-type]
    """Fetch a company-level metric from the database.

    Args:
        metric_name: Name of the metric – e.g.
            ``"contractual_obligations_total"``.

    Returns:
        Metric value (*millions of USD*) or ``None`` if the metric does not
        exist.
    """
    return get_global_financial_metric(metric_name)

# --------------------------  distraction tools  ---------------------------


@_tool
def get_fx_rate_tool(ccy: str) -> Optional[float]:  # type: ignore[valid-type]
    """Return the spot FX rate for *ccy* versus USD.

    This tool is **irrelevant** to the contractual-obligations question but is
    provided to introduce noise into the action space.

    Args:
        ccy: Three-letter ISO currency code (e.g. ``"EUR"``).

    Returns:
        The FX rate (currency → USD) or ``None`` if the currency is absent.
    """
    return get_fx_rate(ccy)


@_tool
def get_obligation_breakdown_by_period_tool(category_name: str) -> List[Tuple[str, float]]:  # noqa: E501
    """Return the period-by-period breakdown for *category_name*.

    Args:
        category_name: Obligation category label (e.g. ``"operating_leases"``).

    Returns:
        A list of ``(period_label, amount)`` tuples such as
        ``[("<1y", 428.0), ("1-3y", 1434.0), ...]``.  An empty list is
        returned if the category is not found.
    """
    return get_obligation_breakdown_by_period(category_name)

###############################################################################
# Helper – deterministic offline computation (for test harness / CI)
###############################################################################


def _offline_compute_answer() -> str:
    """Compute the correct answer *without* an LLM by chaining the tools."""
    target_category = "purchase_obligations"

    # 1️⃣  Ensure the category exists
    if target_category not in list_obligation_categories():
        raise RuntimeError("Required category not present in DB")

    # 2️⃣  Resolve name → id → amount
    cat_id = get_category_id(target_category)
    if cat_id is None:
        raise RuntimeError("Could not resolve category id")

    purchase_total = get_total_amount_by_category_id(cat_id)
    if purchase_total is None:
        raise RuntimeError("Amount for category missing")

    # 3️⃣  Get grand total (preferred metric, fallback to aggregate row)
    overall_total = get_global_financial_metric("contractual_obligations_total")
    if overall_total is None:
        total_id = get_category_id("total")
        if total_id is None:
            raise RuntimeError("Grand total unavailable in DB")
        overall_total = get_total_amount_by_category_id(total_id)

    pct = round((purchase_total / overall_total) * 100)
    return f"{pct}%"

###############################################################################
# Build the smolagents ToolCallingAgent
###############################################################################


def _build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Construct a ToolCallingAgent wired to our domain-specific tools."""

    tool_registry = [
        list_obligation_categories_tool,
        get_category_id_tool,
        get_total_amount_by_category_id_tool,
        get_global_financial_metric_tool,
        # distraction tools
        get_fx_rate_tool,
        get_obligation_breakdown_by_period_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)
    return ToolCallingAgent(tools=tool_registry, model=model, max_steps=10, return_full_result=True)

###############################################################################
# CLI entry-point
###############################################################################


def main() -> None:  # noqa: D401
    parser = argparse.ArgumentParser(description="Run the contractual-obligations QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system-prompt text file")
    parser.add_argument("--output", required=True, help="File where the agent's final answer will be written")
    parser.add_argument("--output_verbose", required=True, help="JSON file for verbose trace / reasoning")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="OpenAI model name or OFFLINE_COMPUTE")
    parser.add_argument("--api_key", default=None, help="OpenAI API key")
    parser.add_argument("--api_base", default=None, help="Custom OpenAI API base URL")
    args = parser.parse_args()

    system_prompt = Path(args.system_prompt_file).read_text()

    # ------------------------------------------------------------------
    # Offline deterministic mode (no LLM needed)
    # ------------------------------------------------------------------
    if args.model_name.upper() == "OFFLINE_COMPUTE":
        answer = _offline_compute_answer()
        Path(args.output).write_text(answer)
        Path(args.output_verbose).write_text(json.dumps({"mode": "offline", "answer": answer}))
        return

    # ------------------------------------------------------------------
    # Normal LLM-backed execution
    # ------------------------------------------------------------------
    agent = _build_agent(args.model_name, args.api_key, args.api_base)
    result = agent.run(system_prompt)
    final_answer = result.output.strip()

    # Persist outputs
    Path(args.output).write_text(final_answer)
    verbose_payload = {
        "output": final_answer,
        "messages": [m.model_dump() if hasattr(m, "model_dump") else str(m) for m in result.messages],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
