import argparse
import json
from pathlib import Path
from typing import List, Optional

# ---------------------------------------------------------------------------
# smolagents imports (provided by the evaluation runtime)
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as make_tool
except ImportError as exc:  # pragma: no cover
    raise ImportError(
        "The `smolagents` library is required to run this script. Install it with `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Business-logic helpers implemented in *tools_augmented.py*
# ---------------------------------------------------------------------------
from tools_augmented import (
    get_company_id,
    get_metric_id,
    get_metric_value,
    get_metric_value_by_name,
    calculate_difference,
    list_available_metrics,
    list_company_years,
)

###############################################################################
# smolagents-compatible wrapper functions                                     #
###############################################################################


@make_tool
def get_company_id_tool(company_name: str) -> int:
    """Return the database *company_id* for ``company_name``.

    Args:
        company_name: Exact name of the company (e.g. "TargetCorp").

    Returns:
        Surrogate integer primary-key identifying the company.
    """

    return get_company_id(company_name)


@make_tool
def get_metric_id_tool(metric_name: str) -> int:
    """Return the database *metric_id* for ``metric_name``.

    Args:
        metric_name: Human-readable metric name (e.g. "Gross Margin Percentage").

    Returns:
        Surrogate integer primary-key identifying the metric.
    """

    return get_metric_id(metric_name)


@make_tool
def get_metric_value_tool(company_id: int, year: int, metric_id: int) -> float:
    """Fetch the numeric *value* for a (company, year, metric) triple.

    Args:
        company_id: Primary-key of the company.
        year: Fiscal year (e.g. 2012).
        metric_id: Primary-key of the metric.

    Returns:
        The stored numeric value as ``float``.
    """

    return get_metric_value(company_id, year, metric_id)


@make_tool
def get_metric_value_by_name_tool(company_name: str, year: int, metric_name: str) -> float:
    """Convenience wrapper to retrieve a metric value using *names*.

    Args:
        company_name: Exact name of the company.
        year: Fiscal year.
        metric_name: Human-readable metric name.

    Returns:
        The requested numeric value as ``float``.
    """

    return get_metric_value_by_name(company_name, year, metric_name)


@make_tool
def calculate_difference_tool(later_value: float, earlier_value: float) -> float:
    """Compute the difference ``later_value − earlier_value``.

    Args:
        later_value: Value for the more-recent period.
        earlier_value: Value for the earlier period.

    Returns:
        Difference rounded to one decimal place.
    """

    return calculate_difference(later_value, earlier_value)


# ----------------------------- optional / decoy -----------------------------


@make_tool
def list_available_metrics_tool() -> List[str]:
    """List all metric names available in the database.

    Returns:
        Alphabetically-sorted list of metric names.
    """

    return list_available_metrics()


@make_tool
def list_company_years_tool(company_name: str) -> List[int]:
    """Return fiscal years for which *any* data exist for ``company_name``.

    Args:
        company_name: Exact name of the company.

    Returns:
        Sorted list of years.
    """

    return list_company_years(company_name)


###############################################################################
# Agent factory                                                               #
###############################################################################

def build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Create and configure a :class:`ToolCallingAgent`."""

    tools = [
        get_company_id_tool,
        get_metric_id_tool,
        get_metric_value_tool,
        get_metric_value_by_name_tool,
        calculate_difference_tool,
        list_available_metrics_tool,
        list_company_years_tool,
    ]

    llm = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tools,
        model=llm,
        max_steps=12,
        verbosity_level=20,
        return_full_result=True,
    )


###############################################################################
# Main CLI                                                                    #
###############################################################################

def main() -> None:  # noqa: D401
    """Run the LLM agent with tool-use and persist its outputs."""

    parser = argparse.ArgumentParser(description="Invoke the financial-analysis agent.")
    parser.add_argument("--system_prompt_file", required=True)
    parser.add_argument("--output", required=True, help="File for the agent's *final* answer")
    parser.add_argument(
        "--output_verbose",
        required=True,
        help="JSON file capturing the agent's reasoning/tool-call transcript",
    )
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613")
    parser.add_argument("--api_key", default=None)
    parser.add_argument("--api_base", default=None)
    args = parser.parse_args()

    # 1️⃣  Load system prompt
    system_prompt = Path(args.system_prompt_file).read_text(encoding="utf-8")

    # 2️⃣  Build and run agent
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    result = agent.run(system_prompt)
    final_answer: str = str(result.output).strip()

    # 3️⃣  Persist outputs
    Path(args.output).write_text(final_answer, encoding="utf-8")

    verbose_payload = {
        "answer": final_answer,
        "messages": [
            m.model_dump() if hasattr(m, "model_dump") else str(m) for m in result.messages
        ],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
