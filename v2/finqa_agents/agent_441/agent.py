import argparse
import json
from pathlib import Path
from typing import List, Optional

from smolagents.models import OpenAIModel
from smolagents import ToolCallingAgent
from smolagents.tools import tool as _tool

# ---------------------------------------------------------------------------
# Domain-specific python helpers (imported from our augmented toolset)
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_canonical_metrics,
    list_aliases_for_metric,
    search_canonical_metrics_by_keyword,
    list_years_for_metric,
    get_metric_amount_for_year,
    list_asset_classes,
    get_securitization_summary,
)

###############################################################################
# smolagents.Tool wrappers – every docstring *must* fully document arguments
###############################################################################

@_tool
def list_canonical_metrics_tool() -> List[str]:
    """Return all canonical metric names stored in the financial database.

    Returns:
        list[str]: A list with every canonical metric name (e.g.  
        "cash_flows_on_retained_interests", "total_assets_securitized", etc.).
    """
    return list_canonical_metrics()


@_tool
def list_aliases_for_metric_tool(metric_name: str) -> List[str]:
    """Return every textual alias that refers to *metric_name*.

    Args:
        metric_name (str): The canonical metric name whose aliases you want
            to retrieve.

    Returns:
        list[str]: Zero or more alias strings that map to *metric_name*.
    """
    return list_aliases_for_metric(metric_name)


@_tool
def search_canonical_metrics_by_keyword_tool(keyword: str) -> List[str]:
    """Search canonical metric names that contain the supplied *keyword*.

    Args:
        keyword (str): Case-insensitive substring to look for inside canonical
            metric names.

    Returns:
        list[str]: Canonical metric names whose identifier contains *keyword*.
    """
    return search_canonical_metrics_by_keyword(keyword)


@_tool
def list_years_for_metric_tool(metric_name: str) -> List[int]:
    """List the fiscal years for which the specified metric has data.

    Args:
        metric_name (str): Canonical metric name for which to fetch the list of
            fiscal years.

    Returns:
        list[int]: Years available for *metric_name*, sorted newest first.
    """
    return list_years_for_metric(metric_name)


@_tool
def get_metric_amount_for_year_tool(metric_name: str, year: int) -> Optional[int]:
    """Fetch the amount (in millions) for (*metric_name*, *year*).

    Args:
        metric_name (str): Canonical metric identifier.
        year (int): Fiscal year of interest (e.g., 2013).

    Returns:
        int | None: The amount in millions if present; otherwise *None*.
    """
    return get_metric_amount_for_year(metric_name, year)


# ----------------------- Additional distraction tools -----------------------
@_tool
def list_asset_classes_tool() -> List[str]:
    """Return all asset classes stored in the database.

    Returns:
        list[str]: Asset-class identifiers such as "residential_mortgages".
    """
    return list_asset_classes()


@_tool
def get_securitization_summary_tool(asset_name: str, year: int) -> Optional[int]:
    """Return the securitization amount for an *asset_name*/*year* pair.

    Args:
        asset_name (str): Name of the asset class (e.g., "auto_loans").
        year (int): Fiscal year you are interested in.

    Returns:
        int | None: Amount in millions if present; otherwise *None*.
    """
    return get_securitization_summary(asset_name, year)

###############################################################################
# Helper – build the ToolCallingAgent
###############################################################################

def build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Instantiate a ToolCallingAgent wired to our finance-specific tools.

    Args:
        model_name (str): The chat-model identifier (e.g., "gpt-3.5-turbo-0613").
        api_key (str | None): API key for the model provider.
        api_base (str | None): Optional custom API base URL.

    Returns:
        ToolCallingAgent: Ready-to-run agent object.
    """

    tools = [
        list_canonical_metrics_tool,
        list_aliases_for_metric_tool,
        search_canonical_metrics_by_keyword_tool,
        list_years_for_metric_tool,
        get_metric_amount_for_year_tool,
        list_asset_classes_tool,
        get_securitization_summary_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    agent = ToolCallingAgent(
        tools=tools,
        model=model,
        max_steps=12,      # generous budget but not excessive
        verbosity_level=1, # low verbosity; we still log everything to JSON
        return_full_result=True,
    )
    return agent

###############################################################################
# CLI entry-point
###############################################################################

def main() -> None:
    parser = argparse.ArgumentParser(description="Run the finance-QA agent with tool support.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system-prompt text file")
    parser.add_argument("--output", required=True, help="File where the agent's final answer will be stored")
    parser.add_argument("--output_verbose", required=True, help="JSON file for the full reasoning trace")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat-model to use")
    parser.add_argument("--api_key", default=None, help="API key (if needed)")
    parser.add_argument("--api_base", default=None, help="Custom API base URL (optional)")
    args = parser.parse_args()

    # 1️⃣  Load system prompt
    system_prompt = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build and run agent
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    run_result = agent.run(system_prompt)

    # 3️⃣  Persist outputs
    Path(args.output).write_text(run_result.output.strip())
    verbose_payload = {
        "output": run_result.output,
        "messages": [m.to_dict() if hasattr(m, "to_dict") else str(m) for m in run_result.messages],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()