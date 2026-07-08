import argparse
import json
from pathlib import Path
from typing import List, Dict, Any, Optional

# ---------------------------------------------------------------------------
# Third-party dependency – smolagents
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.tools import tool  # decorator used to expose a function
    from smolagents.models import OpenAIModel
except ImportError as exc:  # pragma: no cover – installed in eval runtime
    raise ImportError(
        "The 'smolagents' package is required.  Install with 'pip install smolagents'."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific logic lives in *tools_augmented.py*
# ---------------------------------------------------------------------------
import tools_augmented as ta  # noqa: E402 after smolagents import

###############################################################################
# Wrapper functions (each decorated with @tool so smolagents can infer schema)
###############################################################################


@tool
def get_metric_id(metric_name: str) -> int:  # noqa: D401
    """Return the internal identifier of a financial metric.

    Args:
        metric_name: Human-readable name of the metric (case-insensitive).

    Returns:
        The *metric_id* integer used in the database.
    """

    return ta.get_metric_id(metric_name)


@tool
def list_reports(year: int, report_type: Optional[str] = None) -> List[int]:  # noqa: D401
    """List report IDs that were filed in a given calendar year.

    Args:
        year: Four-digit calendar year (e.g. 2017).
        report_type: Optional filter, e.g. "10-K".  If *None*, all reports.

    Returns:
        A list of integer *report_id* values.
    """

    return ta.list_reports(year, report_type)


@tool
def get_line_item_amount(report_id: int, metric_id: int) -> float:  # noqa: D401
    """Retrieve the numeric amount for a given (report, metric) pair.

    Args:
        report_id: Identifier of the report (from *list_reports*).
        metric_id: Identifier of the metric (from *get_metric_id*).

    Returns:
        Amount recorded in the database (unit: USD thousands).
    """

    return ta.get_line_item_amount(report_id, metric_id)


@tool
def get_annual_metric_amount(year: int, metric_name: str) -> float:  # noqa: D401
    """Return the amount for *metric_name* in the annual 10-K of *year*.

    Args:
        year: Four-digit calendar year (e.g. 2016).
        metric_name: Human-readable metric name.

    Returns:
        Amount found in the database (unit: USD thousands).
    """

    return ta.get_annual_metric_amount(year, metric_name)


@tool
def calculate_percentage_change(old_value: float, new_value: float) -> float:  # noqa: D401
    """Compute the percentage change from *old_value* to *new_value*.

    Formula: ``(new − old) / old × 100``

    Args:
        old_value: Baseline numeric amount.
        new_value: New numeric amount.

    Returns:
        Percentage change (positive for increase, negative for decrease).
    """

    return ta.calculate_percentage_change(old_value, new_value)


@tool
def format_percentage(value: float, decimals: int = 3) -> str:  # noqa: D401
    """Format a float as a percentage string with a trailing "%".

    Args:
        value: Numeric value to format.
        decimals: Number of decimal places (default 3).

    Returns:
        Formatted percentage string (e.g. "9.235%").
    """

    return ta.format_percentage(value, decimals)


# ────────────────────────── Supplemental / distraction tools ─────────────────


@tool
def list_metrics_by_category(category: str) -> List[str]:  # noqa: D401
    """Return metric names that belong to a category label.

    Args:
        category: Category label (e.g. "interest", "taxes").

    Returns:
        A list of metric names.
    """

    return ta.list_metrics_by_category(category)


@tool
def get_random_financial_fact(year: int) -> Dict[str, Any]:  # noqa: D401
    """Return a random (metric, amount) pair for the supplied year.

    Args:
        year: Four-digit calendar year.

    Returns:
        A dictionary with keys ``{"metric": str, "amount": float}``.
    """

    return ta.get_random_financial_fact(year)

###############################################################################
# Deterministic fallback – used when --model_name dummy                       #
###############################################################################

def _run_dummy_mode() -> str:  # noqa: D401
    """Return the correct answer without invoking an LLM (offline mode)."""

    metric = "interest net of capitalized interest"
    amt_2016 = ta.get_annual_metric_amount(2016, metric)
    amt_2017 = ta.get_annual_metric_amount(2017, metric)
    pct = ta.calculate_percentage_change(amt_2016, amt_2017)
    return ta.format_percentage(pct, decimals=3).strip()

###############################################################################
# Main command-line entry point                                               #
###############################################################################

def main() -> None:  # noqa: D401
    parser = argparse.ArgumentParser(description="Run the financial QA agent.")
    parser.add_argument("--system_prompt_file", required=True)
    parser.add_argument("--output", required=True)
    parser.add_argument("--output_verbose", required=True)
    parser.add_argument("--model_name", default="dummy", help="Pass 'dummy' for offline mode")
    parser.add_argument("--api_key", default=None)
    parser.add_argument("--api_base", default=None)
    args = parser.parse_args()

    # ───── Dummy (offline) mode ─────
    if args.model_name.lower() == "dummy":
        answer = _run_dummy_mode()
        Path(args.output).write_text(answer)
        Path(args.output_verbose).write_text(
            json.dumps(
                {
                    "mode": "dummy",
                    "answer": answer,
                    "tool_calls": [
                        "get_annual_metric_amount(2016)",
                        "get_annual_metric_amount(2017)",
                        "calculate_percentage_change",
                    ],
                },
                indent=2,
            )
        )
        return

    # ───── Live LLM mode ─────
    system_prompt = Path(args.system_prompt_file).read_text()

    # Build LLM model & agent
    model = OpenAIModel(model_id=args.model_name, api_key=args.api_key, api_base=args.api_base)
    tools_list = [
        get_metric_id,
        list_reports,
        get_line_item_amount,
        get_annual_metric_amount,
        calculate_percentage_change,
        format_percentage,
        list_metrics_by_category,
        get_random_financial_fact,
    ]
    agent = ToolCallingAgent(tools=tools_list, model=model, max_steps=12, return_full_result=True)

    result = agent.run(system_prompt)

    # Persist the concise answer
    final_answer = result.output.strip() if hasattr(result, "output") else str(result).strip()
    Path(args.output).write_text(final_answer)

    # Build a verbose artefact that is resilient to API changes
    try:
        verbose_payload: Any = result.__dict__  # type: ignore[arg-type]
    except Exception:  # pragma: no cover – fallback if object has no __dict__
        verbose_payload = str(result)

    # Always include the final answer for convenience
    if isinstance(verbose_payload, dict):
        verbose_payload.setdefault("output", final_answer)
    else:
        verbose_payload = {"output": final_answer, "raw": verbose_payload}

    Path(args.output_verbose).write_text(json.dumps(verbose_payload, default=str, indent=2))


if __name__ == "__main__":
    main()