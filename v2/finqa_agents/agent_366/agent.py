import argparse
import json
from pathlib import Path
from typing import List, Optional

# ---------------------------------------------------------------------------
# External dependency: *smolagents*
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as make_tool
except ImportError as exc:  # pragma: no cover
    raise ImportError(
        "The 'smolagents' package is required but is not installed. "
        "Install it via `pip install smolagents` before running this script."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific helper functions (our *augmented* toolset)
# ---------------------------------------------------------------------------
from tools_augmented import (  # noqa: E402  – import after package-availability check
    list_available_years,
    get_year_id,
    get_category_id,
    get_benefit_amount_by_ids,
    calculate_percent_growth,
    get_other_financial_metric,
    list_other_metrics,
)

###############################################################################
# Wrap each helper into a smolagents *Tool* with fully-specified docstrings   #
###############################################################################

@make_tool
def list_available_years_tool() -> List[int]:
    """Return all calendar years present in the synthetic database.

    Returns:
        A list with every calendar year (e.g., ``[2010, 2011, 2012, ...]``)
        for which benefit-payment data exist.
    """
    return list_available_years()


@make_tool
def get_year_id_tool(year: int) -> int:
    """Translate a calendar *year* to its internal database identifier.

    Args:
        year: Calendar year expressed as a four-digit integer (e.g., ``2012``).

    Returns:
        The surrogate *id* used internally by the database to reference the
        supplied calendar year.
    """
    return get_year_id(year)


@make_tool
def get_category_id_tool(category_name: str) -> int:
    """Translate a benefit-category name to its internal identifier.

    Args:
        category_name: The exact benefit-category label, for example
            ``"benefit payments"`` or ``"net benefit payments"``.

    Returns:
        The surrogate *id* that represents the requested category within the
        database.
    """
    return get_category_id(category_name)


@make_tool
def get_benefit_amount_by_ids_tool(year_id: int, category_id: int) -> float:
    """Return the amount (in thousands) for a given year/category pair.

    Args:
        year_id: Internal identifier obtained from ``get_year_id_tool``.
        category_id: Internal identifier obtained from ``get_category_id_tool``.

    Returns:
        The numeric amount (expressed in thousands of USD) that corresponds to
        the intersection of *year_id* and *category_id*.
    """
    return get_benefit_amount_by_ids(year_id, category_id)


@make_tool
def calculate_percent_growth_tool(start_value: float, end_value: float) -> float:
    """Compute percentage growth from *start_value* to *end_value*.

    Args:
        start_value: The initial numeric value.
        end_value:   The subsequent numeric value.

    Returns:
        Percentage growth between the two values, rounded to two decimals. For
        example, inputs ``(100.0, 112.6)`` would yield ``12.6``.
    """
    return calculate_percent_growth(start_value, end_value)


# ---------------------------------------------------------------------------
# Optional / distraction tools – not required for the optimal plan
# ---------------------------------------------------------------------------
@make_tool
def get_other_financial_metric_tool(year: int, metric: str) -> float:
    """Retrieve an amount for a non-benefit financial *metric*.

    Args:
        year:   Calendar year for which the metric is requested.
        metric: Name of the financial metric (e.g., ``"total_assets"``).

    Returns:
        The numeric amount associated with the requested *metric* and *year*.
    """
    return get_other_financial_metric(year, metric)


@make_tool
def list_other_metrics_tool() -> List[str]:
    """List the names of all non-benefit financial metrics in the database.

    Returns:
        A list of metric names such as ``["total_assets", "gross_margin", ...]``.
    """
    return list_other_metrics()


###############################################################################
# Helper: build the ToolCallingAgent wired up with our tools
###############################################################################

def build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Instantiate and return a *smolagents* ToolCallingAgent.

    Args:
        model_name: Name (model-id) of the chat model to use, e.g.
            ``"gpt-3.5-turbo-0613"``.
        api_key:    API key for the model provider (OpenAI-compatible).
        api_base:   Optional custom base URL for the API endpoint.

    Returns:
        A configured ``ToolCallingAgent`` ready to execute against the system
        prompt that will be provided at runtime.
    """

    exposed_tools = [
        list_available_years_tool,
        get_year_id_tool,
        get_category_id_tool,
        get_benefit_amount_by_ids_tool,
        calculate_percent_growth_tool,
        # distraction helpers – included to enlarge the action space
        get_other_financial_metric_tool,
        list_other_metrics_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=exposed_tools,
        model=model,
        max_steps=10,          # ample for this relatively simple task
        verbosity_level=20,    # collect detailed reasoning traces
        return_full_result=True,
    )


###############################################################################
# CLI entry-point
###############################################################################

def main() -> None:  # noqa: D401 – simple CLI; not part of public API
    """Run the agent on the supplied system prompt and save the outputs."""

    parser = argparse.ArgumentParser(description="Execute the tool-calling agent on a system prompt.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system-prompt text file")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat-model identifier")
    parser.add_argument("--api_key", default=None, help="API key for the model provider (if required)")
    parser.add_argument("--api_base", default=None, help="Optional custom API base URL")
    parser.add_argument("--output", required=True, help="File where the agent's final answer will be written")
    parser.add_argument(
        "--output_verbose",
        required=True,
        help="JSON file where the agent's reasoning & tool-call history will be stored",
    )
    args = parser.parse_args()

    # 1️⃣  Load the system prompt
    system_prompt = Path(args.system_prompt_file).read_text(encoding="utf-8")

    # 2️⃣  Build and run the agent
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    agent_result = agent.run(system_prompt)

    # 3️⃣  Persist the outputs
    final_answer: str = agent_result.output.strip()
    Path(args.output).write_text(final_answer, encoding="utf-8")

    verbose_payload = {
        "final_answer": final_answer,
        "messages": [m.to_dict() if hasattr(m, "to_dict") else str(m) for m in agent_result.messages],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()