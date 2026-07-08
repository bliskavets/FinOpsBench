import argparse
import json
from pathlib import Path
from typing import List, Optional

# ---------------------------------------------------------------------------
# Third-party dependency -----------------------------------------------------
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as make_tool
except ImportError as exc:  # pragma: no cover – required at runtime
    raise ImportError(
        "The 'smolagents' package is required but not installed.\n"
        "Install it with `pip install smolagents` before running this script."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific helpers (our augmented tool layer) -------------------------
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_all_metrics,
    search_metrics,
    get_metric_unit,
    get_metric_periods,
    get_values,
    calculate_average,
    get_quarterly_average,  # ❗ decoy – keeps search space big
)

###############################################################################
# 1️⃣  Wrap python helpers so that *smol-agents* can expose them as tools     #
###############################################################################

@make_tool
def list_all_metrics_tool() -> List[str]:
    """Return **all** metric names stored in the finance database."""
    return list_all_metrics()


@make_tool
def search_metrics_tool(keyword: str) -> List[str]:
    """Search metric names for a *substring* (case-insensitive).

    Args:
        keyword: Substring to look for inside each metric name. The search is
            performed in a case-insensitive way.

    Returns:
        A list of every metric name that contains the supplied *keyword*.  The
        list can be empty if nothing matches.
    """
    return search_metrics(keyword)


@make_tool
def get_metric_unit_tool(metric_name: str) -> str:
    """Return the unit of measure used for *metric_name*.

    Args:
        metric_name: Exact identifier of the metric (for example,
            ``"net_realized_capital_gains_after_tax"``).

    Returns:
        The unit string (e.g. "%" or "USD million").
    """
    return get_metric_unit(metric_name)


@make_tool
def get_metric_periods_tool(metric_name: str) -> List[str]:
    """List reporting periods available for *metric_name*.

    Args:
        metric_name: Exact identifier of the metric whose period codes you want
            to see.

    Returns:
        Period codes such as ``["FY", "Q1", "Q2", "Q3", "Q4"]``.
    """
    return get_metric_periods(metric_name)


@make_tool
def get_values_tool(metric_name: str, period_code: str, years_json: str) -> str:
    """Fetch numeric values for *metric_name* / *period_code* in given years.

    Args:
        metric_name: Exact name of the metric to query.
        period_code: Reporting period (``"FY"``, ``"Q1"`` …).
        years_json: JSON-encoded list of fiscal years, for example
            ``"[2002, 2003, 2004]"``.

    Returns:
        A JSON-encoded list of floats in *the same order* the years were
        supplied.
    """
    return get_values(metric_name, period_code, years_json)


@make_tool
def calculate_average_tool(numbers_json: str) -> float:
    """Return the arithmetic mean of a JSON list of numbers.

    Args:
        numbers_json: JSON-encoded list of floats.

    Returns:
        Average value rounded to one decimal place.
    """
    return calculate_average(numbers_json)


@make_tool
def get_quarterly_average_tool(metric_name: str, year: int) -> float:
    """Average the four quarterly values for *metric_name* in *year*.

    This is a **decoy tool** – it is *not* required for the optimal plan but is
    included to enlarge the search space.

    Args:
        metric_name: Metric identifier.
        year: Fiscal year (e.g., 2003).

    Returns:
        The average of Q1–Q4 values for the specified metric and year.
    """
    return get_quarterly_average(metric_name, year)


# List of tool objects passed to the agent -----------------------------------
TOOLS = [
    list_all_metrics_tool,
    search_metrics_tool,
    get_metric_unit_tool,
    get_metric_periods_tool,
    get_values_tool,
    calculate_average_tool,
    get_quarterly_average_tool,  # decoy
]

###############################################################################
# 2️⃣  Build the ToolCallingAgent                                            #
###############################################################################

def build_agent(
    model_name: str,
    api_key: Optional[str],
    api_base: Optional[str] = None,
) -> ToolCallingAgent:
    """Instantiate and return a *smol-agents* ToolCallingAgent.

    Args:
        model_name: Chat-model name / ID understood by
            `smolagents.models.OpenAIModel`.
        api_key: API key required by the model provider.
        api_base: Alternative API base URL.  Leave *None* to use the provider
            default.

    Returns:
        A ready-to-run ToolCallingAgent wired up with our tool suite.
    """
    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=TOOLS,
        model=model,
        max_steps=12,
        verbosity_level=20,
        return_full_result=True,
    )

###############################################################################
# 3️⃣  CLI entry-point                                                       #
###############################################################################

def main() -> None:  # noqa: D401 – simple runner
    """Run the LLM agent on the provided system prompt and save outputs."""

    parser = argparse.ArgumentParser(description="Run the financial QA agent (smol-agents).")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat model to use")
    parser.add_argument("--api_key", default=None, help="API key for the chat model provider")
    parser.add_argument("--api_base", default=None, help="Optional alternative API base URL")
    parser.add_argument("--output", required=True, help="File where the agent's *final* answer will be written")
    parser.add_argument(
        "--output_verbose",
        required=True,
        help="JSON file capturing reasoning & tool-call history",
    )
    args = parser.parse_args()

    # ---------------------------------------------------------------------
    # 1. Load the system prompt
    # ---------------------------------------------------------------------
    system_prompt = Path(args.system_prompt_file).read_text()

    # ---------------------------------------------------------------------
    # 2. Build & run the agent
    # ---------------------------------------------------------------------
    agent = build_agent(args.model_name, args.api_key, args.api_base)
    result = agent.run(system_prompt)

    final_answer = result.output.strip()

    # ---------------------------------------------------------------------
    # 3. Persist outputs
    # ---------------------------------------------------------------------
    Path(args.output).write_text(final_answer)

    # Serialise verbose data (messages may include non-serialisable objects)
    messages_serialisable = []
    for m in result.messages:
        try:
            messages_serialisable.append(m.dict())  # type: ignore[attr-defined]
        except Exception:
            messages_serialisable.append(str(m))

    verbose_payload = {
        "final_output": final_answer,
        "messages": messages_serialisable,
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
