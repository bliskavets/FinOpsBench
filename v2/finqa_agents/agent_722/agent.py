import argparse
import json
from pathlib import Path
from typing import Optional, Tuple, List, Dict, Any

# ---------------------------------------------------------------------------
# 3rd-party dependency (provided by the evaluation infra)
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _make_tool
except ImportError as exc:  # pragma: no cover
    raise ImportError(
        "The 'smolagents' package is required but not installed. "
        "Install it via `pip install smolagents` before running this script."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific helpers coming from the augmented toolset
# ---------------------------------------------------------------------------
from tools_augmented import (
    get_metric_id_by_name,
    get_year_id,
    get_financial_value_with_unit,
    convert_to_millions,
    get_metric_value_in_millions,
    compute_percentage_change,
    list_available_metrics,
    get_random_financial_value,
)

################################################################################
#                           Tool wrappers                                       #
################################################################################
# Note: smolagents inspects function signatures & *docstrings* to auto-generate
#       the JSON schema used for tool calls.  Every argument **must** have a
#       description under an "Args:" section and the return value under
#       "Returns:" – otherwise a DocstringParsingException is raised.
################################################################################

@_make_tool
def get_metric_id_by_name_tool(metric_name: str) -> int:
    """Return the internal identifier for a given metric name.

    Args:
        metric_name: Exact string stored in *financial_metrics.metric_name*.

    Returns:
        The `metric_id` integer that other tables use as a foreign key.
    """
    return get_metric_id_by_name(metric_name)


@_make_tool
def get_year_id_tool(calendar_year: int) -> int:
    """Map a calendar year (e.g. 2016) to its surrogate ID in the DB.

    Args:
        calendar_year: Four-digit calendar year (e.g. 2016).

    Returns:
        The surrogate `year_id` integer used as primary key in *years* table.
    """
    return get_year_id(calendar_year)


@_make_tool
def get_financial_value_with_unit_tool(calendar_year: int, metric_name: str) -> Dict[str, Any]:
    """Fetch the raw amount & its unit for a (year, metric) pair.

    Args:
        calendar_year: Four-digit calendar year (e.g. 2016).
        metric_name: Metric whose value is requested.

    Returns:
        A dictionary with keys ``amount`` (float) and ``unit`` (str).
    """
    amount, unit = get_financial_value_with_unit(calendar_year, metric_name)
    return {"amount": amount, "unit": unit}


@_make_tool
def convert_to_millions_tool(amount: float, unit: str) -> float:
    """Convert *amount* from its stored *unit* to millions of USD.

    Args:
        amount: Numeric amount to convert.
        unit: Unit string as stored in DB (e.g. "kUSD", "MUSD").

    Returns:
        The value expressed in **millions** of USD.
    """
    return convert_to_millions(amount, unit)


@_make_tool
def get_metric_value_in_millions_tool(calendar_year: int, metric_name: str) -> float:
    """Convenience wrapper that directly returns metric value in millions.

    Args:
        calendar_year: Target fiscal year (e.g. 2015).
        metric_name: Metric to retrieve.

    Returns:
        Metric value already converted to millions of USD.
    """
    return get_metric_value_in_millions(calendar_year, metric_name)


@_make_tool
def compute_percentage_change_tool(previous: float, current: float, precision: int = 1) -> str:
    """Calculate percentage change from *previous* to *current*.

    Args:
        previous: Base value (denominator).
        current:  New value (numerator).
        precision: Number of decimal places to keep (default 1).

    Returns:
        Pretty-formatted percentage string, e.g. "1.9%".
    """
    return compute_percentage_change(previous, current, precision)

# ----------------------------  Distractor tools  ----------------------------
@_make_tool
def list_available_metrics_tool() -> List[str]:
    """List every metric present in the database.

    Returns:
        A list of metric names (strings).  Mostly a distraction.
    """
    return list_available_metrics()


@_make_tool
def get_random_financial_value_tool(calendar_year: int) -> Dict[str, Any]:
    """Return a random (metric, amount, unit) triple for the given year.

    Args:
        calendar_year: Year from which to sample a random metric value.

    Returns:
        A dictionary with keys ``metric_name``, ``amount`` and ``unit``.
    """
    name, amount, unit = get_random_financial_value(calendar_year)
    return {"metric_name": name, "amount": amount, "unit": unit}

################################################################################
#                               Agent builder                                  #
################################################################################

def build_agent(
    model_name: str = "gpt-3.5-turbo-0613",
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> ToolCallingAgent:
    """Construct a *ToolCallingAgent* wired to the finance toolset.

    Args:
        model_name: OpenAI model identifier (e.g. "gpt-3.5-turbo-0613").
        api_key:    API key for the chosen provider.
        api_base:   Optional custom API base.

    Returns:
        An instance of ``ToolCallingAgent`` ready to be run.
    """

    tools = [
        get_metric_id_by_name_tool,
        get_year_id_tool,
        get_financial_value_with_unit_tool,
        convert_to_millions_tool,
        get_metric_value_in_millions_tool,
        compute_percentage_change_tool,
        # Distractors ↓
        list_available_metrics_tool,
        get_random_financial_value_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    agent = ToolCallingAgent(
        tools=tools,
        model=model,
        max_steps=12,
        verbosity_level=20,  # high verbosity so reasoning ends in verbose file
        return_full_result=True,
    )
    return agent

################################################################################
#                             CLI entry-point                                  #
################################################################################

def main() -> None:
    parser = argparse.ArgumentParser(description="Run the synthetic-finance QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to system prompt text file")
    parser.add_argument("--output", required=True, help="File to write the agent's final answer")
    parser.add_argument("--output_verbose", required=True, help="JSON file with reasoning & tool calls")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Model name for the LLM")
    parser.add_argument("--api_key", default=None, help="API key (if required)")
    parser.add_argument("--api_base", default=None, help="Custom API base URL (optional)")
    args = parser.parse_args()

    # 1️⃣  Load system prompt
    system_prompt = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build & run agent
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    run_result = agent.run(system_prompt)

    final_answer: str = run_result.output.strip()

    # 3️⃣  Persist outputs
    Path(args.output).write_text(final_answer)

    # Convert message objects (if present) to plain dicts so they are JSON-serialisable
    def _msg_to_dict(m):
        return m.to_dict() if hasattr(m, "to_dict") else str(m)

    verbose_payload = {
        "final_answer": final_answer,
        "messages": [_msg_to_dict(m) for m in run_result.messages],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
