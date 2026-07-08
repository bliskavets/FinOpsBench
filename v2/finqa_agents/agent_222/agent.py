import argparse
import json
from pathlib import Path
from typing import List, Optional, Any

from smolagents.models import OpenAIModel
from smolagents import ToolCallingAgent
from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Domain-specific *database abstraction* tools (imported from tools_augmented)
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_available_metrics,
    resolve_metric_alias,
    get_metric_id,
    get_yearly_metric,
    compute_percentage_change,
    get_country_metric,
    list_countries,
)

###############################################################################
# Wrapper helpers – convert plain python callables into `Tool` objects
###############################################################################


@_make_tool
def list_available_metrics_tool() -> List[str]:
    """Return all canonical metric names available in the database.

    Returns:
        List[str]: An alphabetically sorted list containing every canonical
        metric name stored in the *MetricCatalog* table.
    """
    return list_available_metrics()


@_make_tool
def resolve_metric_alias_tool(alias: str) -> Optional[str]:
    """Resolve a *metric alias* to its canonical form.

    Args:
        alias (str): A possible alias (case-insensitive), e.g. "rfr".

    Returns:
        Optional[str]: The canonical metric name if the alias exists;
        otherwise ``None``.
    """
    return resolve_metric_alias(alias)


@_make_tool
def get_metric_id_tool(metric_name: str) -> int:
    """Translate a canonical metric name to the internal **metric_id** key.

    Args:
        metric_name (str): The exact canonical name as stored in the
            *MetricCatalog* table (e.g. "Risk-Free Interest Rate").

    Returns:
        int: The unique `metric_id` associated with the provided name.
    """
    return get_metric_id(metric_name)


@_make_tool
def get_yearly_metric_tool(metric_id: int, year: int) -> float:
    """Fetch the numeric *value* for a given metric and calendar year.

    Args:
        metric_id (int): Internal identifier obtained via `get_metric_id`.
        year (int): Calendar year of interest (e.g. 2005).

    Returns:
        float: The stored numeric value for (*metric_id*, *year*).
    """
    return get_yearly_metric(metric_id, year)


@_make_tool
def compute_percentage_change_tool(old_value: float, new_value: float) -> float:
    """Compute percentage change from *old_value* → *new_value*.

    Args:
        old_value (float): The reference value (denominator).
        new_value (float): The new value (numerator).

    Returns:
        float: The percentage change computed as ``((new−old)/old) × 100``.
    """
    return compute_percentage_change(old_value, new_value)


# -------------------------- Supplementary tools ---------------------------


@_make_tool
def get_country_metric_tool(country_code: str, metric_name: str, year: int) -> Optional[float]:
    """Retrieve a metric value for a specific *country* and *year*.

    Args:
        country_code (str): ISO country code, e.g. "US".
        metric_name (str): Canonical metric name (case sensitive).
        year (int): Calendar year.

    Returns:
        Optional[float]: The metric value if present, otherwise ``None``.
    """
    return get_country_metric(country_code, metric_name, year)


@_make_tool
def list_countries_tool() -> List[str]:
    """List all country codes contained in the *Country* table.

    Returns:
        List[str]: ISO country codes sorted alphabetically.
    """
    return list_countries()


###############################################################################
# Factory helper: build a ToolCallingAgent wired to the above wrappers
###############################################################################

def build_agent(
    model_name: str = "gpt-3.5-turbo-0613",
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> ToolCallingAgent:
    """Create and return a `ToolCallingAgent` instance.

    Args:
        model_name (str, optional): OpenAI-compatible chat model name.
        api_key (str, optional): API key for the chosen provider.
        api_base (str, optional): Alternative base URL for the API.

    Returns:
        ToolCallingAgent: A configured agent ready for inference.
    """

    tool_objects = [
        list_available_metrics_tool,
        resolve_metric_alias_tool,
        get_metric_id_tool,
        get_yearly_metric_tool,
        compute_percentage_change_tool,
        get_country_metric_tool,
        list_countries_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    agent = ToolCallingAgent(
        tools=tool_objects,
        model=model,
        max_steps=12,  # generous allowance
        verbosity_level=20,  # include reasoning in verbose trace
        return_full_result=True,
    )
    return agent


# ---------------------------------------------------------------------------
# CLI entry-point – mirrors the specification used by the evaluation harness
# ---------------------------------------------------------------------------

def main() -> None:
    parser = argparse.ArgumentParser(description="Run the financial QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file")
    parser.add_argument("--output", required=True, help="Where to write the agent's final answer")
    parser.add_argument("--output_verbose", required=True, help="JSON file to store the full agent run (reasoning & tool calls)")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat model to use")
    parser.add_argument("--api_key", default=None, help="API key for the model provider")
    parser.add_argument("--api_base", default=None, help="Optional custom API base URL")
    args = parser.parse_args()

    # 1️⃣  Load system prompt
    system_prompt = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build and run the agent
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    run_result = agent.run(system_prompt)
    final_answer: str = run_result.output.strip()

    # 3️⃣  Persist outputs
    Path(args.output).write_text(final_answer)

    # Store verbose trace (messages + final answer)
    verbose_payload: dict[str, Any] = {
        "output": final_answer,
        "messages": [m.model_dump() if hasattr(m, "model_dump") else str(m) for m in run_result.messages],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
