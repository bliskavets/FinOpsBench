import argparse
import json
from pathlib import Path
from typing import Any, Dict, List, Optional

# ---------------------------------------------------------------------------
# External dependency – smolagents                                             
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _make_tool
except ImportError as exc:  # pragma: no cover – handled by evaluation infra
    raise ImportError(
        "The 'smolagents' package is required to run this script. "
        "Install it via `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific helpers – the AUGMENTED toolbox                              
# ---------------------------------------------------------------------------
from tools_augmented import (
    get_report_id_by_date,
    get_category_id_by_name,
    get_num_options_millions,
    get_num_options_millions_by_labels,
    sum_num_options_across_categories,
    get_weighted_avg_exercise_price,
    get_aggregate_intrinsic_value,
    calculate_percentage,
)

###############################################################################
#  Tool wrappers (1 wrapper == 1 tool exposed to the LLM)                     #
###############################################################################


@_make_tool
def get_report_id_by_date_tool(report_date: str) -> int:
    """Return the internal *report_id* for a given ISO-formatted report date.

    Args:
        report_date: Report date in the format ``YYYY-MM-DD`` (e.g. ``"2015-12-26"``).

    Returns:
        The integer surrogate key that uniquely identifies the requested report date in
        the database.
    """
    return get_report_id_by_date(report_date)


@_make_tool
def get_category_id_by_name_tool(category_name: str) -> int:
    """Return the internal *category_id* for a stock-option category label.

    Args:
        category_name: Human-readable category such as ``"vested"`` or ``"total"``.

    Returns:
        The integer surrogate key that uniquely identifies the requested category.
    """
    return get_category_id_by_name(category_name)


@_make_tool
def get_num_options_millions_tool(report_id: int, category_id: int) -> float:
    """Return the number of options (in millions) for the given report & category IDs.

    Args:
        report_id: Surrogate key obtained from ``get_report_id_by_date``.
        category_id: Surrogate key obtained from ``get_category_id_by_name``.

    Returns:
        Number of stock-option awards outstanding (millions of options).
    """
    return get_num_options_millions(report_id, category_id)


@_make_tool
def get_num_options_millions_by_labels_tool(report_date: str, category_name: str) -> float:
    """Convenience wrapper that fetches *num_options_millions* using human-readable labels.

    Internally this tool calls ``get_report_id_by_date`` and ``get_category_id_by_name``
    before retrieving the metric.

    Args:
        report_date: ISO date string (e.g. ``"2015-12-26"``).
        category_name: Category label (e.g. ``"vested"``).

    Returns:
        Number of options outstanding (in millions) for the specified combination.
    """
    return get_num_options_millions_by_labels(report_date, category_name)


@_make_tool
def sum_num_options_across_categories_tool(report_date: str, category_names: List[str]) -> float:
    """Return the combined *num_options_millions* for several categories on one date.

    Args:
        report_date: ISO date string.
        category_names: List of category labels whose option counts should be summed.

    Returns:
        Aggregate number of options (in millions) across the requested categories.
    """
    return sum_num_options_across_categories(report_date, category_names)


@_make_tool
def get_weighted_avg_exercise_price_tool(report_date: str, category_name: str) -> float:
    """Return the weighted-average exercise price for a given category and date.

    Args:
        report_date: ISO date string.
        category_name: Category label.

    Returns:
        Weighted-average exercise price expressed in USD.
    """
    return get_weighted_avg_exercise_price(report_date, category_name)


@_make_tool
def get_aggregate_intrinsic_value_tool(report_date: str, category_name: str) -> float:
    """Return the aggregate intrinsic value (in millions of USD).

    Args:
        report_date: ISO date string.
        category_name: Category label.

    Returns:
        Aggregate intrinsic value for the specified category/date.
    """
    return get_aggregate_intrinsic_value(report_date, category_name)


@_make_tool
def calculate_percentage_tool(numerator: float, denominator: float, rounding: int = 0) -> str:
    """Compute *numerator / denominator* as a percentage string.

    Args:
        numerator: The part value.
        denominator: The whole value.
        rounding: Number of decimal places to round to; ``0`` → nearest whole percent.

    Returns:
        Formatted percentage string, e.g. ``"82%"`` or ``"82.3%"``.
    """
    return calculate_percentage(numerator, denominator, rounding)


###############################################################################
# Helper – construct a ToolCallingAgent                                      #
###############################################################################

def build_agent(
    model_name: str = "gpt-3.5-turbo-0613",
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> ToolCallingAgent:
    """Create and return a ``ToolCallingAgent`` wired to the wrapped tools.

    Args:
        model_name: Identifier for the chat model (defaults to OpenAI ``gpt-3.5-turbo-0613``).
        api_key: API key if required by the backend.
        api_base: Optional custom API base URL.

    Returns:
        Configured ``ToolCallingAgent`` instance ready for inference.
    """

    tool_objects = [
        get_report_id_by_date_tool,
        get_category_id_by_name_tool,
        get_num_options_millions_tool,
        get_num_options_millions_by_labels_tool,
        sum_num_options_across_categories_tool,
        get_weighted_avg_exercise_price_tool,
        get_aggregate_intrinsic_value_tool,
        calculate_percentage_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    agent = ToolCallingAgent(
        tools=tool_objects,
        model=model,
        max_steps=10,        # safety cap to avoid infinite loops
        verbosity_level=20,  # include chain-of-thought & tool calls in trace
        return_full_result=True,
    )
    return agent


###############################################################################
# Utility – serialise *run_result* into JSON                                 #
###############################################################################

def _serialise_run_result(run_result: Any) -> Dict[str, Any]:
    """Convert smolagents ``run_result`` into a JSON-serialisable dict."""

    def _serialise_messages(msgs):
        serialised = []
        for m in msgs:
            if hasattr(m, "role") and hasattr(m, "content"):
                serialised.append({"role": m.role, "content": m.content})
            else:
                serialised.append(str(m))
        return serialised

    data: Dict[str, Any] = {"repr": str(run_result)}

    if hasattr(run_result, "output"):
        data["output"] = run_result.output
    if hasattr(run_result, "messages"):
        data["messages"] = _serialise_messages(run_result.messages)  # type: ignore[attr-defined]
    if hasattr(run_result, "trace"):
        data["trace"] = list(map(str, run_result.trace))  # type: ignore[attr-defined]

    return data


###############################################################################
# CLI entry-point                                                             
###############################################################################

def main() -> None:  # noqa: D401
    """Run the agent with the supplied system prompt and persist outputs."""

    parser = argparse.ArgumentParser(description="Execute the financial-analysis agent with tool support.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file")
    parser.add_argument("--output", required=True, help="File where the agent's final answer will be written")
    parser.add_argument("--output_verbose", required=True, help="JSON file capturing reasoning & tool calls")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat model name")
    parser.add_argument("--api_key", default=None, help="API key for the chat-model provider (if needed)")
    parser.add_argument("--api_base", default=None, help="Custom API base URL (optional)")
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # 1️⃣  Read system prompt                                            
    # ------------------------------------------------------------------
    system_prompt: str = Path(args.system_prompt_file).read_text(encoding="utf-8")

    # ------------------------------------------------------------------
    # 2️⃣  Create & run the agent                                        
    # ------------------------------------------------------------------
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    run_result = agent.run(system_prompt)

    # ------------------------------------------------------------------
    # 3️⃣  Persist outputs                                               
    # ------------------------------------------------------------------
    final_answer: str = run_result.output.strip() if hasattr(run_result, "output") else str(run_result).strip()

    Path(args.output).write_text(final_answer, encoding="utf-8")

    verbose_payload = _serialise_run_result(run_result)
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, ensure_ascii=False, indent=2), encoding="utf-8")


if __name__ == "__main__":  # pragma: no cover
    main()