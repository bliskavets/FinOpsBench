import argparse
import json
from pathlib import Path
from typing import Any, Dict, List, Optional

# ---------------------------------------------------------------------------
# External dependency – supplied by the evaluation harness
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent, Tool
    from smolagents.tools import tool as _make_tool
    from smolagents.models import OpenAIModel
except ImportError as exc:  # pragma: no cover
    raise ImportError(
        "The 'smolagents' package is required but missing. Install it via `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific helpers implemented earlier in *tools_augmented.py*
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_lease_metric_names,
    get_raw_metric_amount,
    sum_metric_adjustments,
    get_final_metric_amount,
    calculate_percentage_change,
    total_outstanding_financial_guarantees,
    list_open_legal_cases,
)

###############################################################################
#                             ── TOOL WRAPPERS ──                            #
###############################################################################


@_make_tool
def list_lease_metric_names_tool() -> List[str]:
    """Return every metric name stored in the lease-metrics catalogue.

    Returns:
        List[str]: Alphabetically sorted metric names.
    """

    return list_lease_metric_names()


@_make_tool
def get_raw_metric_amount_tool(year: int, metric_name: str) -> float:
    """Retrieve the *un-adjusted* amount reported for a lease-metric.

    Args:
        year (int): Fiscal year, e.g. 2006.
        metric_name (str): Exact metric label, e.g. "minimum rental".

    Returns:
        float: Amount (in **millions USD**) recorded for the metric/year.
    """

    return get_raw_metric_amount(year, metric_name)


@_make_tool
def sum_metric_adjustments_tool(year: int, metric_name: str) -> float:
    """Return the net effect of all row-level adjustments applied to a metric.

    Args:
        year (int): Fiscal year to query.
        metric_name (str): Lease-metric label.

    Returns:
        float: Sum of adjustments (may be positive, negative, or zero).
    """

    return sum_metric_adjustments(year, metric_name)


@_make_tool
def get_final_metric_amount_tool(year: int, metric_name: str) -> float:
    """Return the fully-adjusted lease-metric amount (raw + adjustments).

    Args:
        year (int): Fiscal year.
        metric_name (str): Lease-metric label.

    Returns:
        float: Final amount in millions of USD.
    """

    return get_final_metric_amount(year, metric_name)


@_make_tool
def calculate_percentage_change_tool(old_value: float, new_value: float) -> float:
    """Compute the percentage change from ``old_value`` → ``new_value``.

    Args:
        old_value (float): Baseline value.
        new_value (float): Comparison value.

    Returns:
        float: Percentage change rounded to one decimal place.
    """

    return calculate_percentage_change(old_value, new_value)


# ----------------------------- Distractor tools -----------------------------


@_make_tool
def total_outstanding_financial_guarantees_tool() -> float:
    """Return the aggregate USD amount of all financial guarantees issued."""

    return total_outstanding_financial_guarantees()


@_make_tool
def list_open_legal_cases_tool() -> List[Dict[str, str]]:
    """Return basic information about legal cases currently marked as *open*."""

    return list_open_legal_cases()


###############################################################################
#                       ── AGENT CONSTRUCTION HELPER ──                      #
###############################################################################


def _build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]):
    """Instantiate a ToolCallingAgent wired with our tool wrappers.

    A special sentinel value **"offline"** builds a deterministic stub that
    executes the optimal plan without querying an LLM.  This facilitates unit
    tests and environments without Internet connectivity.
    """

    # ── OFFLINE (stub) ────────────────────────────────────────────────────
    if model_name.lower() == "offline":

        class _OfflineAgent:  # minimal duck-typed substitute
            def run(self, _prompt: str):
                # Locate metric name
                metric = next(n for n in list_lease_metric_names() if "minimum rental" in n.lower())
                # Compute answer
                amt_2006 = get_final_metric_amount(2006, metric)
                amt_2008 = get_final_metric_amount(2008, metric)
                pct = calculate_percentage_change(amt_2006, amt_2008)

                class _Result:
                    def __init__(self, output: str):
                        self.output = output
                        self.messages = [
                            {"role": "system", "content": "offline mode – no LLM invocation"}
                        ]

                return _Result(f"{pct}%")

        return _OfflineAgent()

    # ── REAL LLM ──────────────────────────────────────────────────────────
    tools: List[Tool] = [
        list_lease_metric_names_tool,
        get_raw_metric_amount_tool,
        sum_metric_adjustments_tool,
        get_final_metric_amount_tool,
        calculate_percentage_change_tool,
        total_outstanding_financial_guarantees_tool,
        list_open_legal_cases_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tools,
        model=model,
        max_steps=12,
        verbosity_level=20,
        return_full_result=True,
    )


###############################################################################
#                                 ── CLI ──                                  #
###############################################################################


def _json_safe(obj: Any) -> Any:
    """Best-effort conversion of arbitrary objects to JSON-serialisable forms."""
    try:
        json.dumps(obj)
        return obj  # already serialisable
    except TypeError:
        return str(obj)


def main() -> None:
    """Entry-point: run the agent on the given system prompt."""

    parser = argparse.ArgumentParser(description="Run the financial QA agent.")
    parser.add_argument("--system_prompt_file", required=True)
    parser.add_argument("--output", required=True)
    parser.add_argument("--output_verbose", required=True)
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613")
    parser.add_argument("--api_key", default=None)
    parser.add_argument("--api_base", default=None)
    args = parser.parse_args()

    # 1️⃣  Read system prompt
    system_prompt = Path(args.system_prompt_file).read_text(encoding="utf-8")

    # 2️⃣  Build agent
    agent = _build_agent(args.model_name, args.api_key, args.api_base)

    # 3️⃣  Run agent
    result = agent.run(system_prompt)
    final_answer: str = str(result.output).strip()

    # 4️⃣  Persist plain answer
    Path(args.output).write_text(final_answer, encoding="utf-8")

    # 5️⃣  Persist verbose artefacts – ensure JSON serialisable
    verbose_payload: Dict[str, Any] = {
        "output": final_answer,
        "messages": [_json_safe(m) for m in getattr(result, "messages", [])],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2), encoding="utf-8")


if __name__ == "__main__":  # pragma: no cover
    main()