import argparse
import json
from pathlib import Path
from typing import List, Tuple, Optional

# ---------------------------------------------------------------------------
# Third-party dependency – smolagents
# ---------------------------------------------------------------------------
try:
    from smolagents.tools import tool as _make_tool
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
except ImportError as exc:  # pragma: no cover – provided in evaluation env
    raise ImportError(
        "The 'smolagents' package is required to run the agent.\n"
        "Install it with `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific helper functions implemented in tools_augmented.py
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_all_metrics as _list_all_metrics,
    search_metrics as _search_metrics,
    get_metric_id as _get_metric_id,
    get_available_dates as _get_available_dates,
    get_metric_value as _get_metric_value,
    get_latest_metric_value as _get_latest_metric_value,
    calculate_percentage as _calculate_percentage,
    compute_year_over_year_change as _compute_year_over_year_change,
)

###############################################################################
#  ⬇⬇⬇  WRAPPER DEFINITIONS – each has a fully-documented docstring so that  ⬇⬇⬇
#          smolagents can auto-generate a JSON schema without errors.          
###############################################################################

@_make_tool
def list_all_metrics() -> List[str]:
    """Return every metric name stored in the data warehouse.

    Returns:
        List[str]: Alphabetically sorted list containing each *metric_name*
        present in the *metrics_dim* table.
    """
    return _list_all_metrics()


@_make_tool
def search_metrics(keyword: str) -> List[str]:
    """Search for metric names containing *keyword* (case-insensitive).

    Args:
        keyword (str): Free-text fragment to look for inside the metric names.
            Example: "pension" will match "prepaid pension cost", etc.

    Returns:
        List[str]: All matching metric names ordered alphabetically.
    """
    return _search_metrics(keyword)


@_make_tool
def get_metric_id(metric_name: str) -> int:
    """Retrieve the internal identifier (metric_id) for *metric_name*.

    Args:
        metric_name (str): Exact textual label of the metric whose surrogate
            key you need (e.g., "prepaid pension cost").

    Returns:
        int: The unique *metric_id* as stored in the `metrics_dim` table.
    """
    return _get_metric_id(metric_name)


@_make_tool
def get_available_dates(metric_name: str) -> List[str]:
    """List all snapshot dates for *metric_name*.

    Args:
        metric_name (str): Exact name of the metric.

    Returns:
        List[str]: Ascending list of ISO date strings ("YYYY-MM-DD").
    """
    return _get_available_dates(metric_name)


@_make_tool
def get_metric_value(metric_name: str, date: str) -> float:
    """Fetch the value of *metric_name* on a particular *date*.

    Args:
        metric_name (str): Exact metric name.
        date (str): ISO date string ("YYYY-MM-DD") representing the desired
            reporting date.

    Returns:
        float: Numeric amount (in thousands of USD) recorded for that metric
        on the supplied date.
    """
    return _get_metric_value(metric_name, date)


@_make_tool
def get_latest_metric_value(metric_name: str) -> Tuple[str, float]:
    """Return the most recent (date, value) tuple for *metric_name*.

    Args:
        metric_name (str): Exact metric name.

    Returns:
        Tuple[str, float]: A 2-tuple where element 0 is the latest snapshot
        date ("YYYY-MM-DD") and element 1 is the corresponding numeric value
        (in thousands of USD).
    """
    return _get_latest_metric_value(metric_name)


@_make_tool
def calculate_percentage(numerator: float, denominator: float, decimals: int = 1) -> str:
    """Compute a percentage and format it with a percent sign.

    Args:
        numerator (float): Value appearing on the top of the fraction.
        denominator (float): Value on the bottom of the fraction. Must not be
            zero.
        decimals (int, optional): Number of digits after the decimal point in
            the formatted output. Defaults to **1**.

    Returns:
        str: Percentage expressed as a string, e.g., "37.8%".
    """
    return _calculate_percentage(numerator, denominator, decimals)


@_make_tool
def compute_year_over_year_change(metric_name: str, start_date: str, end_date: str, decimals: int = 2) -> str:
    """Distractor helper – percentage change between two dates.

    Args:
        metric_name (str): Exact metric name to analyse.
        start_date (str): ISO date string for the *baseline* period.
        end_date (str): ISO date string for the *comparison* period.
        decimals (int, optional): Decimal precision for the returned string.
            Defaults to **2**.

    Returns:
        str: YoY change formatted as a string with a trailing percent sign.
    """
    return _compute_year_over_year_change(metric_name, start_date, end_date, decimals)

###############################################################################
#                         AGENT CONSTRUCTION HELPER                           #
###############################################################################

def build_agent(
    model_name: str = "gpt-3.5-turbo-0613",
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> ToolCallingAgent:
    """Create and configure the smolagents ToolCallingAgent.

    Args:
        model_name (str, optional): Name of the OpenAI-compatible chat model to
            use. Defaults to "gpt-3.5-turbo-0613".
        api_key (str, optional): OpenAI API key. If the environment already
            contains *OPENAI_API_KEY* this can be left as **None**.
        api_base (str, optional): Custom base URL for an OpenAI-compatible
            endpoint. Defaults to **None** (i.e., the official API).

    Returns:
        ToolCallingAgent: A ready-to-use agent instance wired to the wrappers
        defined above.
    """

    tool_objects = [
        list_all_metrics,
        search_metrics,
        get_metric_id,
        get_available_dates,
        get_metric_value,
        get_latest_metric_value,
        calculate_percentage,
        compute_year_over_year_change,  # distractor
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tool_objects,
        model=model,
        max_steps=12,          # generous planning horizon
        verbosity_level=20,    # rich debug traces → output_verbose
        return_full_result=True,
    )

###############################################################################
#                               CLI entry-point                               #
###############################################################################

def _serialize_messages(messages):
    """Convert ChatMessage objects (or any unknown type) into JSON-serialisable
    data structures.  Falls back to `str(obj)` when necessary."""
    serialised = []
    for m in messages:
        if hasattr(m, "model_dump"):
            try:
                serialised.append(m.model_dump())
                continue
            except Exception:  # pragma: no cover – safety net
                pass
        # Fallbacks
        try:
            serialised.append(m.__dict__)  # may work for simple classes
        except Exception:  # noqa: BLE001 – broad except is deliberate here
            serialised.append(str(m))
    return serialised


def main() -> None:  # noqa: D401 – imperative mood is fine
    """Run the LLM agent on the provided system prompt and save results."""

    parser = argparse.ArgumentParser(description="Execute the pension-analytics agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file")
    parser.add_argument("--output", required=True, help="File where the agent's *final* answer is written")
    parser.add_argument("--output_verbose", required=True, help="JSON file capturing the full agent trace")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat-model to use (OpenAI style)")
    parser.add_argument("--api_key", default=None, help="OpenAI API key (if not set in env)")
    parser.add_argument("--api_base", default=None, help="Custom OpenAI API base URL (optional)")
    args = parser.parse_args()

    # 1️⃣  Read system prompt
    system_prompt: str = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build and invoke agent
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    run_result = agent.run(system_prompt)
    final_answer: str = run_result.output.strip()

    # 3️⃣  Persist outputs
    Path(args.output).write_text(final_answer)

    verbose_payload = {
        "output": run_result.output,
        "messages": _serialize_messages(run_result.messages),
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
