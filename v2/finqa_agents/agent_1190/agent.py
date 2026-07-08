import argparse
import json
from pathlib import Path
from typing import List, Optional

# ---------------------------------------------------------------------------
# Third-party dependency – smolagents must be available in the runtime.
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _make_tool
except ImportError as exc:  # pragma: no cover
    raise ImportError(
        "The 'smolagents' package is required; install it with `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific primitives imported from our augmented tool layer
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_companies,
    list_metrics_for_company,
    list_years_for_metric,
    fetch_metric_value,
    compute_percentage_change,
    average_metric,
)

# ---------------------------------------------------------------------------
# Wrap each primitive in a smolagents-compatible @tool decorator so that the
# LLM can invoke them through the function-calling interface.  IMPORTANT: each
# docstring *must* include a description for every argument, otherwise
# smolagents will raise a DocstringParsingException.
# ---------------------------------------------------------------------------


@_make_tool
def list_companies_tool() -> List[str]:
    """Return an alphabetically-sorted list of all companies stored in the database.

    Returns:
        List[str]: A list containing company names as strings.
    """
    return list_companies()


@_make_tool
def list_metrics_for_company_tool(company_name: str) -> List[str]:
    """Return the financial metrics that exist for a specific company.

    Args:
        company_name (str): The exact name of the company whose metrics you
            wish to enumerate.

    Returns:
        List[str]: A list of metric names associated with *company_name*.
    """
    return list_metrics_for_company(company_name)


@_make_tool
def list_years_for_metric_tool(company_name: str, metric_name: str) -> List[int]:
    """List fiscal years for which *metric_name* is available for *company_name*.

    Args:
        company_name (str): The company of interest.
        metric_name  (str): The financial metric to look up (e.g., "net_revenue").

    Returns:
        List[int]: Sorted list of fiscal years (e.g., [2007, 2008]).
    """
    return list_years_for_metric(company_name, metric_name)


@_make_tool
def fetch_metric_value_tool(company_name: str, metric_name: str, year: int) -> float:
    """Fetch a single metric value (in millions USD) from the database.

    Args:
        company_name (str): Exact company name.
        metric_name  (str): Metric to retrieve.
        year         (int): Fiscal year (e.g., 2008).

    Returns:
        float: The metric value expressed in millions of US dollars.
    """
    return fetch_metric_value(company_name, metric_name, year)


@_make_tool
def compute_percentage_change_tool(previous: float, current: float, rounding: int = 1) -> str:
    """Compute the percentage change from *previous* to *current*.

    Args:
        previous (float): The earlier value.
        current  (float): The later value.
        rounding (int, optional): Decimal places in result (default: 1).

    Returns:
        str: Percentage change formatted like "2.4%".
    """
    return compute_percentage_change(previous, current, rounding)


@_make_tool
def average_metric_tool(company_name: str, metric_name: str) -> float:
    """Return the arithmetic mean of a metric across all available years.

    NOTE: This tool is not required for the optimal solution path; it is
    provided as a possible distraction.

    Args:
        company_name (str): Target company.
        metric_name  (str): Metric whose average you want.

    Returns:
        float: Average value (in millions USD).
    """
    return average_metric(company_name, metric_name)


# ---------------------------------------------------------------------------
# Helper function: assemble the ToolCallingAgent
# ---------------------------------------------------------------------------

def _build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Create an agent instance wired up with all available tools.

    Args:
        model_name (str): ID of the chat model (e.g., "gpt-3.5-turbo-0613").
        api_key (str | None): Optional API key for the model provider.
        api_base (str | None): Optional custom API base URL.

    Returns:
        ToolCallingAgent: Configured agent ready to run.
    """
    tools = [
        list_companies_tool,
        list_metrics_for_company_tool,
        list_years_for_metric_tool,
        fetch_metric_value_tool,
        compute_percentage_change_tool,
        average_metric_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tools,
        model=model,
        max_steps=15,  # ample budget; optimal plan requires far fewer
        verbosity_level=20,
        return_full_result=True,
    )


# ---------------------------------------------------------------------------
# CLI entry-point – read system prompt ➜ invoke agent ➜ persist outputs.
# ---------------------------------------------------------------------------

def main() -> None:  # noqa: D401
    """Run the QA agent with the given system prompt and save its outputs."""

    parser = argparse.ArgumentParser(description="Execute the financial-analysis agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system-prompt text file")
    parser.add_argument("--output", required=True, help="Where to write the agent's *short* answer")
    parser.add_argument("--output_verbose", required=True, help="JSON file capturing the full reasoning trace")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat model identifier")
    parser.add_argument("--api_key", default=None, help="API key for the model provider (if needed)")
    parser.add_argument("--api_base", default=None, help="Alternative API base URL (optional)")
    args = parser.parse_args()

    # 1️⃣  Load system prompt text
    system_prompt = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build & run agent
    agent = _build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)

    result = agent.run(system_prompt)
    final_answer = result.output.strip()

    # 3️⃣  Persist outputs
    Path(args.output).write_text(final_answer)

    # Convert messages to JSON-serialisable form
    messages_payload = [
        m.model_dump() if hasattr(m, "model_dump") else str(m) for m in result.messages
    ]
    verbose_payload = {
        "output": result.output,
        "messages": messages_payload,
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
