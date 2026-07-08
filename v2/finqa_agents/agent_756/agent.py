import argparse
import json
from pathlib import Path
from typing import List, Optional

# ---------------------------------------------------------------------------
# External dependency: smolagents ------------------------------------------
try:
    from smolagents import ToolCallingAgent  # type: ignore
    from smolagents.models import OpenAIModel  # type: ignore
    from smolagents.tools import tool as _tool  # type: ignore
except ImportError as exc:  # pragma: no cover – eval infra is expected to have it
    raise ImportError(
        "The 'smolagents' package is required to run agent.py. Install with\n"
        "`pip install smolagents` before execution."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific functions backed by our augmented SQLite DB --------------
from tools_augmented import (
    get_canonical_metric_names,
    resolve_metric_id,
    get_years_for_metric,
    get_metric_value,
    compute_percentage_change,
    get_stock_price_on,  # distraction tool
)

###############################################################################
# Wrap raw functions as *smolagents* tools with richly-described docstrings   #
###############################################################################

@_tool
def list_canonical_metric_names_tool() -> List[str]:
    """Return all canonical metric names stored in the finance database.

    Args:
        None

    Returns:
        A list of strings where each string is a canonical metric name as
        recorded in the *metrics.name* column.
    """
    return get_canonical_metric_names()


@_tool
def resolve_metric_id_tool(name_or_alias: str) -> int:  # noqa: D401
    """Resolve *name_or_alias* (canonical name **or** alias) to a metric id.

    Args:
        name_or_alias: Human-readable reference to the metric.  This can be the
            exact canonical name (e.g.
            "weighted average risk-free interest rate") **or** any registered
            alias (e.g. "weighted avg risk-free rate").  Matching is
            case-insensitive.

    Returns:
        The internal integer *metric_id* that uniquely identifies the metric
        inside the database.

    Raises:
        RuntimeError: If the supplied *name_or_alias* cannot be resolved.
    """
    metric_id = resolve_metric_id(name_or_alias)
    if metric_id is None:
        raise RuntimeError(f"Metric '{name_or_alias}' cannot be resolved.")
    return metric_id


@_tool
def list_years_for_metric_tool(metric_id: int) -> List[int]:  # noqa: D401
    """List fiscal years that have a recorded value for *metric_id*.

    Args:
        metric_id: The integer identifier obtained from *resolve_metric_id*.

    Returns:
        A list of integers (e.g. [2006, 2007, 2008]) representing the fiscal
        years for which the metric has stored values.
    """
    return get_years_for_metric(metric_id)


@_tool
def get_metric_value_tool(metric_id: int, year: int) -> float:  # noqa: D401
    """Fetch the numeric value for (*metric_id*, *year*).

    Args:
        metric_id: Integer id of the metric (see *resolve_metric_id*).
        year: Fiscal year of interest (e.g. 2008).

    Returns:
        The stored numeric value.  For percentage-type metrics the value is
        stored plain (e.g. 2.58 for 2.58 %).
    """
    return get_metric_value(metric_id, year)


@_tool
def compute_percentage_change_tool(new_value: float, old_value: float) -> float:  # noqa: D401
    """Compute the percentage change from *old_value* to *new_value*.

    Args:
        new_value: The later/updated value.
        old_value: The earlier/reference value.

    Returns:
        The percentage change expressed as a signed float.  A negative result
        indicates a decrease.
    """
    return compute_percentage_change(new_value, old_value)


@_tool
def get_stock_price_on_tool(date: str) -> float:  # noqa: D401
    """Return the (synthetic) closing stock price for *date*.

    This is a distraction tool not required for solving the target task but
    provided to enlarge the action space.

    Args:
        date: ISO-8601 date string of the form YYYY-MM-DD.

    Returns:
        Closing stock price (float).
    """
    return get_stock_price_on(date)

###############################################################################
# Helper to build the agent --------------------------------------------------
###############################################################################

def build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Construct and return a *ToolCallingAgent* wired up with all tools."""

    tools = [
        list_canonical_metric_names_tool,
        resolve_metric_id_tool,
        list_years_for_metric_tool,
        get_metric_value_tool,
        compute_percentage_change_tool,
        get_stock_price_on_tool,  # noise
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
# CLI wrapper ----------------------------------------------------------------
###############################################################################

def main() -> None:  # noqa: D401
    """Run the LLM agent with the provided system prompt and persist outputs."""

    parser = argparse.ArgumentParser(description="Run the financial QA agent with tool usage.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to system prompt text file")
    parser.add_argument("--output", required=True, help="Write the agent's final answer here")
    parser.add_argument(
        "--output_verbose",
        required=True,
        help="Write a JSON blob with the agent's reasoning & tool calls here",
    )
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat model name")
    parser.add_argument("--api_key", default=None, help="API key (if required by model)")
    parser.add_argument("--api_base", default=None, help="Alternative API base URL (optional)")
    args = parser.parse_args()

    # 1️⃣  Load system prompt
    system_prompt: str = Path(args.system_prompt_file).read_text()

    # 2️⃣  Instantiate the agent and run it
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)

    result = agent.run(system_prompt)
    final_answer: str = result.output.strip()

    # 3️⃣  Persist outputs
    Path(args.output).write_text(final_answer)

    verbose_payload = {
        "answer": final_answer,
        "messages": [str(m) for m in result.messages],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()