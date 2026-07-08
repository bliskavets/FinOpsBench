import argparse
import json
from pathlib import Path
from typing import Any, Dict, List, Optional, Union

# ---------------------------------------------------------------------------
# External dependency – smolagents
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _make_tool
except ImportError as exc:  # pragma: no cover – installed in eval container
    raise ImportError(
        "The 'smolagents' package is required to run the agent. Install it via\n"
        "pip install smolagents before execution."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific functions imported from our toolbox
# ---------------------------------------------------------------------------
from tools_augmented import (
    get_fiscal_year_end_date,
    list_available_share_metrics,
    get_share_metric,
    list_dilutive_equivalent_sources,
    get_dilutive_equivalent_by_source,
    get_all_dilutive_equivalents,
    list_misc_financial_items,
    get_misc_financial_item_value,
    ratio_to_percentage,
)

###############################################################################
# Each toolbox function is wrapped with @tool so the LLM can call it.          #
# Docstrings MUST describe **all** parameters for smolagents to auto-generate  #
# a JSON schema that the model can work with.                                  #
###############################################################################


@_make_tool
def get_fiscal_year_end_date_tool(year: int) -> str:
    """Return the fiscal year-end date for *year*.

    Args:
        year: Fiscal year (e.g., ``2014``).

    Returns:
        Fiscal year-end date as an ISO-formatted string (``YYYY-MM-DD``).
    """

    return get_fiscal_year_end_date(year)


@_make_tool
def list_available_share_metrics_tool(year: int) -> List[str]:
    """List all share-count metric codes stored for *year*.

    Args:
        year: Fiscal year for which to list metric codes.

    Returns:
        A list of metric code strings (e.g., ``["AVG_BASIC", "AVG_DILUTED"]``).
    """

    return list_available_share_metrics(year)


@_make_tool
def get_share_metric_tool(year: int, metric_code: str) -> int:
    """Return the value of a specific share-count metric.

    Args:
        year: Fiscal year (e.g., ``2014``).
        metric_code: Metric identifier (e.g., ``"AVG_DILUTED"``).

    Returns:
        Metric value expressed *in thousands of shares*.
    """

    return get_share_metric(year, metric_code)


@_make_tool
def list_dilutive_equivalent_sources_tool(year: int) -> List[str]:
    """List all recorded sources of dilutive share equivalents for *year*.

    Args:
        year: Fiscal year to inspect.

    Returns:
        A list of source code strings (e.g., ``["SBP", "CONVERTIBLE_NOTES"]``).
    """

    return list_dilutive_equivalent_sources(year)


@_make_tool
def get_dilutive_equivalent_by_source_tool(year: int, source_code: str) -> int:
    """Return dilutive share equivalents for a given source.

    Args:
        year: Fiscal year (e.g., ``2014``).
        source_code: Dilution source code (e.g., ``"SBP"`` for share-based plans).

    Returns:
        Number of dilutive share equivalents *in thousands of shares*.
    """

    return get_dilutive_equivalent_by_source(year, source_code)


@_make_tool
def get_all_dilutive_equivalents_tool(year: int) -> Dict[str, int]:
    """Return a mapping of all dilutive-equivalent sources for *year*.

    Args:
        year: Fiscal year to query.

    Returns:
        Dictionary mapping ``source_code → equiv_value`` (values in thousands).
    """

    return get_all_dilutive_equivalents(year)


# ---------------------------------------------------------------------------
# -----------------------  Decoy / distraction tools  -----------------------
# ---------------------------------------------------------------------------


@_make_tool
def list_misc_financial_items_tool(year: int) -> List[str]:
    """Return names of miscellaneous financial items stored for *year*.

    *This tool is **not** required for solving the task but is exposed to add
    complexity to the environment.*

    Args:
        year: Fiscal year.

    Returns:
        List of item names.
    """

    return list_misc_financial_items(year)


@_make_tool
def get_misc_financial_item_value_tool(year: int, item: str) -> float:
    """Return the numeric value of a miscellaneous financial item.

    Args:
        year: Fiscal year.
        item: Item name as returned by :pyfunc:`list_misc_financial_items_tool`.

    Returns:
        Item value as a floating-point number (units vary per item).
    """

    return get_misc_financial_item_value(year, item)


# ---------------------------------------------------------------------------
# Math helper
# ---------------------------------------------------------------------------

@_make_tool
def ratio_to_percentage_tool(
    numerator: Union[int, float],
    denominator: Union[int, float],
    decimals: int = 2,
) -> str:
    """Convert ``numerator / denominator`` into a percentage string.

    Args:
        numerator: Numerator of the ratio.
        denominator: Denominator of the ratio (must be non-zero).
        decimals: Number of decimal places to include (default ``2``).

    Returns:
        Percentage formatted as a string with the requested precision,
        suffixed by the percent sign (e.g., ``"2.23%"``).
    """

    return ratio_to_percentage(numerator, denominator, decimals)


###############################################################################
#                    Agent construction & CLI entry-point                     #
###############################################################################

def build_agent(
    model_name: str = "gpt-3.5-turbo-0613",
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> ToolCallingAgent:
    """Create and configure a :class:`ToolCallingAgent` instance.

    Args:
        model_name: Chat-model identifier understood by *smolagents* / OpenAI.
        api_key:   OpenAI API key (if required by the runtime environment).
        api_base:  Alternative API base URL (Azure / local proxy etc.).

    Returns:
        Configured :class:`ToolCallingAgent` ready for inference.
    """

    tool_objects = [
        get_fiscal_year_end_date_tool,
        list_available_share_metrics_tool,
        get_share_metric_tool,
        list_dilutive_equivalent_sources_tool,
        get_dilutive_equivalent_by_source_tool,
        get_all_dilutive_equivalents_tool,
        list_misc_financial_items_tool,      # distraction
        get_misc_financial_item_value_tool,  # distraction
        ratio_to_percentage_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    agent = ToolCallingAgent(
        tools=tool_objects,
        model=model,
        max_steps=12,          # generous step budget
        verbosity_level=20,    # full traces in verbose JSON
        return_full_result=True,
    )
    return agent


# ---------------------------------------------------------------------------
# Main CLI – the evaluation harness will invoke this
# ---------------------------------------------------------------------------

def main() -> None:  # noqa: D401 – simple CLI wrapper
    """Run the LLM agent with the supplied system prompt and persist outputs."""

    parser = argparse.ArgumentParser(description="Execute the financial analytics agent with tool access.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system-prompt text file")
    parser.add_argument("--output", required=True, help="File where the agent's final answer will be written")
    parser.add_argument("--output_verbose", required=True, help="JSON file storing the agent's reasoning & tool calls")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat model name recognised by smolagents")
    parser.add_argument("--api_key", default=None, help="OpenAI API key (if needed)")
    parser.add_argument("--api_base", default=None, help="OpenAI API base URL (optional)")
    args = parser.parse_args()

    # ---------------------------------------------------------------------
    # 1️⃣  Read the system prompt text
    # ---------------------------------------------------------------------
    system_prompt: str = Path(args.system_prompt_file).read_text(encoding="utf-8")

    # ---------------------------------------------------------------------
    # 2️⃣  Build and invoke the agent
    # ---------------------------------------------------------------------
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)

    result = agent.run(system_prompt)
    final_answer: str = result.output.strip()

    # ---------------------------------------------------------------------
    # 3️⃣  Persist outputs – plain answer & verbose trace
    # ---------------------------------------------------------------------
    Path(args.output).write_text(final_answer, encoding="utf-8")

    verbose_payload: Dict[str, Any] = {
        "output": final_answer,
        "messages": [m.to_dict() if hasattr(m, "to_dict") else str(m) for m in result.messages],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
