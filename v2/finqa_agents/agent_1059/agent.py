import argparse
import json
from pathlib import Path
from typing import Any, Dict, List, Optional

from smolagents import ToolCallingAgent  # type: ignore
from smolagents.models import OpenAIModel  # type: ignore
from smolagents.tools import tool as make_tool  # type: ignore

# ---------------------------------------------------------------------------
# Domain-specific low-level functions implemented in tools_augmented.py
# ---------------------------------------------------------------------------
from tools_augmented import (
    search_property_types,
    list_available_years,
    list_available_metrics,
    get_metric_value,
    get_random_financial_fact,
)

###############################################################################
#                             Tool wrappers                                   #
###############################################################################
# NOTE:  smolagents validates that every parameter appearing in the Python
# signature is **documented** in the docstring.  Failure to do so raises a
# DocstringParsingException.  Each wrapper therefore follows the pattern:
#   """Short sentence.
#   
#   Args:
#       <param>: <description>
#   Returns:
#       <type>: <description>
#   """
# ---------------------------------------------------------------------------


@make_tool
def search_property_types_tool(keyword: str) -> List[Dict[str, Any]]:
    """Search property-type names for a keyword.

    Args:
        keyword: Sub-string to match (case-insensitive) against the *name* field.

    Returns:
        A list of dictionaries – each with keys ``id``, ``name`` and ``region`` –
        for every property type whose *name* contains the supplied **keyword**.
    """
    return search_property_types(keyword)


@make_tool
def list_available_years_tool(property_type_id: int) -> List[int]:
    """List fiscal years with data for a property type.

    Args:
        property_type_id: Numeric identifier of the property type (see
            ``search_property_types_tool`` results).

    Returns:
        Ordered list of integers representing fiscal years for which *any*
        metrics are recorded for the given **property_type_id**.
    """
    return list_available_years(property_type_id)


@make_tool
def list_available_metrics_tool(property_type_id: int, year: int) -> List[str]:
    """Enumerate metric names for a property type in a given year.

    Args:
        property_type_id: Numeric identifier of the property type.
        year: Fiscal year of interest (e.g. 2017).

    Returns:
        List of metric strings – for example ``["pct_total_noi", "property_count"]`` –
        that exist for the (property_type_id, year) pair.
    """
    return list_available_metrics(property_type_id, year)


@make_tool
def get_metric_value_tool(property_type_id: int, year: int, metric: str) -> float:
    """Retrieve a specific numeric metric value.

    Args:
        property_type_id: Numeric identifier of the property type.
        year: Fiscal year of interest.
        metric: Name of the metric (e.g. ``"pct_total_noi"``).

    Returns:
        The floating-point value for the requested metric.  For example, for
        ``metric='pct_total_noi'`` the function might return ``17.2``.
    """
    return get_metric_value(property_type_id, year, metric)


@make_tool
def get_random_financial_fact_tool() -> str:
    """Return an arbitrary (possibly irrelevant) financial fact.

    Args:
        None

    Returns:
        A human-readable sentence containing a random fact drawn from the
        database.  Primarily included to add noise to the tool set – it is *not*
        required for solving the main task.
    """
    return get_random_financial_fact()

###############################################################################
#                              Agent factory                                  #
###############################################################################

def build_agent(
    model_name: str = "gpt-3.5-turbo-0613",
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> ToolCallingAgent:
    """Create a ToolCallingAgent wired to the domain-specific tools.

    Args:
        model_name: Identifier for the chat model (defaults to OpenAI nomenclature).
        api_key: API key for the underlying model provider (if required).
        api_base: Optional alternate base URL for the API.

    Returns:
        A configured ``ToolCallingAgent`` instance ready to run.
    """

    tools = [
        search_property_types_tool,
        list_available_years_tool,
        list_available_metrics_tool,
        get_metric_value_tool,
        get_random_financial_fact_tool,  # decoy – not essential for the optimal plan
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tools,
        model=model,
        max_steps=12,
        verbosity_level=1,
        return_full_result=True,
    )

###############################################################################
#                          Utility: serialise messages                        #
###############################################################################

def _serialise_messages(raw_msgs) -> List[Dict[str, str]]:
    """Convert smolagents ChatMessage objects into JSON-serialisable dicts."""
    serialised: List[Dict[str, str]] = []
    for m in raw_msgs:
        serialised.append({
            "role": getattr(m, "role", "unknown"),
            "content": getattr(m, "content", str(m)),
        })
    return serialised

###############################################################################
#                                CLI entry-point                              #
###############################################################################

def main() -> None:
    parser = argparse.ArgumentParser(description="Invoke the financial-QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system-prompt text file")
    parser.add_argument("--output", required=True, help="File where the agent's final answer will be written")
    parser.add_argument("--output_verbose", required=True, help="JSON file capturing the full agent run")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat-model name")
    parser.add_argument("--api_key", default=None, help="Model provider API key")
    parser.add_argument("--api_base", default=None, help="Alternate API base URL")
    args = parser.parse_args()

    # 1️⃣  Read system prompt --------------------------------------------------
    system_prompt: str = Path(args.system_prompt_file).read_text(encoding="utf-8")

    # 2️⃣  Instantiate & run agent -------------------------------------------
    agent: ToolCallingAgent = build_agent(
        model_name=args.model_name, api_key=args.api_key, api_base=args.api_base
    )

    run_result = agent.run(system_prompt)

    final_answer: str = run_result.output.strip() if hasattr(run_result, "output") else str(run_result).strip()

    # 3️⃣  Persist outputs -----------------------------------------------------
    Path(args.output).write_text(final_answer, encoding="utf-8")

    verbose_payload: Dict[str, Any] = {
        "output": final_answer,
        "messages": _serialise_messages(getattr(run_result, "messages", [])),
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
