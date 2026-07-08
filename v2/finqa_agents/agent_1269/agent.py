import argparse
import json
from pathlib import Path
from typing import List, Optional, Dict, Any

# ---------------------------------------------------------------------------
# External dependencies provided by the evaluation environment.
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.tools import tool as _make_tool
    from smolagents.models import OpenAIModel
except ImportError as exc:  # pragma: no cover – the package is supplied in eval env
    raise ImportError(
        "The 'smolagents' package is required to run the agent. "
        "Please install it with:  pip install smolagents"
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific tool functions coming from our augmented toolkit.
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_available_metrics,
    get_metric_id_by_name,
    list_years_for_metric,
    get_metric_value,
    compute_average,
    # Distractors – intentionally exposed to enlarge the search space
    get_total_revenue_for_year,
    get_quarter_ids_for_year,
    get_quarterly_metric_value,
    get_interest_income_breakdown,
)

###############################################################################
# Wrap every raw function with the @tool decorator so that *smolagents* can   #
# advertise them to the language model.  VERY IMPORTANT: each docstring must  #
# contain an explicit description of **every** argument, otherwise            #
# `smolagents` will throw DocstringParsingException when generating a JSON    #
# schema for OpenAI tool calling.                                             #
###############################################################################


@_make_tool
def list_available_metrics_tool() -> List[str]:
    """Return the list of metric names that are present in the database."""
    return list_available_metrics()


@_make_tool
def get_metric_id_by_name_tool(metric_name: str) -> int:
    """Resolve a metric name to its internal integer id.

    Args:
        metric_name: Human-readable name of the metric (e.g. "interest_income").

    Returns:
        The primary-key id that uniquely identifies the metric inside the
        `metrics` table.
    """
    return get_metric_id_by_name(metric_name)


@_make_tool
def list_years_for_metric_tool(metric_id: int) -> List[int]:
    """List all fiscal years for which a value exists for *metric_id*.

    Args:
        metric_id: The internal id of the metric as returned by
            `get_metric_id_by_name_tool`.

    Returns:
        A chronologically sorted list of fiscal years (e.g. `[2017, 2018]`).
    """
    return list_years_for_metric(metric_id)


@_make_tool
def get_metric_value_tool(metric_id: int, year: int) -> float:
    """Retrieve the numeric amount (in millions of USD) for a metric/year pair.

    Args:
        metric_id: Internal id of the metric obtained from
            `get_metric_id_by_name_tool`.
        year: Fiscal year for which the value is requested (e.g. `2018`).

    Returns:
        The amount expressed in **millions of USD**.
    """
    return get_metric_value(metric_id, year)


@_make_tool
def compute_average_tool(values: List[float]) -> float:
    """Compute the arithmetic mean of the supplied list of numbers.

    Args:
        values: A non-empty list of numeric values (floats).

    Returns:
        The arithmetic average of *values*.
    """
    return compute_average(values)

# ---------------------------------------------------------------------------
# Distractor wrappers – they are NOT required for the shortest correct plan,  #
# but we expose them to make the environment more challenging.                #
# ---------------------------------------------------------------------------


@_make_tool
def get_total_revenue_for_year_tool(year: int) -> float:
    """Return total revenue for the given year (distractor).

    Args:
        year: Fiscal year (e.g. `2018`).

    Returns:
        Revenue in millions of USD.
    """
    return get_total_revenue_for_year(year)


@_make_tool
def get_quarter_ids_for_year_tool(year: int) -> List[int]:
    """List quarter identifiers that belong to a fiscal year (distractor).

    Args:
        year: Fiscal year whose quarters should be listed.

    Returns:
        A list of integer `quarter_id` values (e.g. `[101, 102, 103, 104]`).
    """
    return get_quarter_ids_for_year(year)


@_make_tool
def get_quarterly_metric_value_tool(metric_id: int, quarter_id: int) -> float:
    """Retrieve a quarterly value for the given metric/quarter pair (distractor).

    Args:
        metric_id: Internal id of the metric.
        quarter_id: Identifier of the quarter as obtained from
            `get_quarter_ids_for_year_tool`.

    Returns:
        The quarterly amount in millions of USD.
    """
    return get_quarterly_metric_value(metric_id, quarter_id)


@_make_tool
def get_interest_income_breakdown_tool(year: int) -> Dict[str, float]:
    """Provide a domestic / foreign breakdown of interest income (distractor).

    Args:
        year: Fiscal year for which the breakdown is desired (e.g. `2017`).

    Returns:
        A mapping from `source` (e.g. "domestic") to amount (millions USD).
    """
    return get_interest_income_breakdown(year)

###############################################################################
# Helper that instantiates a ToolCallingAgent wired with ALL wrappers above  #
###############################################################################

def build_agent(
    model_name: str = "gpt-3.5-turbo-0613",
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> ToolCallingAgent:
    """Create a ToolCallingAgent instance pre-loaded with our tool set.

    Args:
        model_name: OpenAI chat-model identifier.
        api_key:    OpenAI API key (or `None` to use env var `OPENAI_API_KEY`).
        api_base:   Optional custom base URL for the OpenAI API.

    Returns:
        A configured `ToolCallingAgent` ready to answer questions.
    """

    tool_registry = [
        # Core tools needed for the optimal plan
        list_available_metrics_tool,
        get_metric_id_by_name_tool,
        list_years_for_metric_tool,
        get_metric_value_tool,
        compute_average_tool,
        # Distractor tools
        get_total_revenue_for_year_tool,
        get_quarter_ids_for_year_tool,
        get_quarterly_metric_value_tool,
        get_interest_income_breakdown_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tool_registry,
        model=model,
        max_steps=12,      # reasonable step budget
        verbosity_level=20,  # keep full trace for debugging
        return_full_result=True,
    )

###############################################################################
# Command-line interface                                                     #
###############################################################################

def main() -> None:  # pragma: no cover – CLI utility
    """Run the agent on the supplied system prompt and store the outputs."""

    parser = argparse.ArgumentParser(description="Run the financial-analysis agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file.")
    parser.add_argument("--output", required=True, help="File where the agent's answer will be written.")
    parser.add_argument("--output_verbose", required=True, help="JSON file with the detailed reasoning trace.")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat model to use via OpenAI API.")
    parser.add_argument("--api_key", default=None, help="OpenAI API key (or set env OPENAI_API_KEY).")
    parser.add_argument("--api_base", default=None, help="Custom OpenAI API base URL, if any.")
    args = parser.parse_args()

    # 1️⃣  Read the system prompt that instructs the LLM what to do.
    system_prompt: str = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build and run the agent.
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    agent_result = agent.run(system_prompt)

    # `agent_result.output` – the model's final answer (string)
    final_answer: str = str(agent_result.output).strip()

    # 3️⃣  Persist outputs.
    Path(args.output).write_text(final_answer, encoding="utf-8")

    # Store the full interaction (messages) for debugging / grading.
    verbose_payload: Dict[str, Any] = {
        "final_answer": final_answer,
        "messages": [
            m.model_dump() if hasattr(m, "model_dump") else str(m) for m in agent_result.messages
        ],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
