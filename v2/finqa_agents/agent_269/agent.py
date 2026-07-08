import argparse
import json
from pathlib import Path
from typing import List, Any, Optional

# ---------------------------------------------------------------------------
# External dependency from *smolagents* (present in evaluation environment)
# ---------------------------------------------------------------------------
try:
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _make_tool
    from smolagents import ToolCallingAgent
except ImportError as e:  # pragma: no cover
    raise ImportError(
        "The 'smolagents' package is required for agent execution. "
        "Install it via `pip install smolagents`."
    ) from e

# ---------------------------------------------------------------------------
# Domain-specific tool functions (augmented toolset) 🗄️
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_metrics,
    search_metric,
    list_available_years,
    retrieve_metric_value,
    get_effective_tax_rate,   # distractor
    get_operating_cash_flow,  # distractor
)

###############################################################################
# 🛠️  Tool wrappers exposed to the LLM                                        #
###############################################################################


@_make_tool
def list_metrics_tool() -> List[str]:
    """List every metric name stored in the finance database.

    Returns:
        A list of metric names, sorted alphabetically.
    """
    return list_metrics()


@_make_tool
def search_metric_tool(keyword: str) -> List[str]:
    """Find metric names that contain *keyword* (case-insensitive).

    Args:
        keyword: Text fragment to look for inside metric names (case-insensitive).

    Returns:
        A list of metric names matching the search criterion.
    """
    return search_metric(keyword)


@_make_tool
def list_available_years_tool(metric_name: str) -> List[int]:
    """Return fiscal years for which *metric_name* has stored values.

    Args:
        metric_name: Exact metric name as stored in the database.

    Returns:
        A sorted list of fiscal years (e.g. ``[2018, 2019]``).
    """
    return list_available_years(metric_name)


@_make_tool
def retrieve_metric_value_tool(metric_name: str, year: int) -> float:
    """Fetch the numeric value for *metric_name* in *year*.

    Args:
        metric_name: Exact metric name.
        year: Fiscal year for which the value is requested.

    Returns:
        The numeric value stored in the database (e.g. ``19.4``).
    """
    return retrieve_metric_value(metric_name, year)


# ---------------------------------------------------------------------------
# Distractor helpers – not needed for the optimal solution                    
# ---------------------------------------------------------------------------


@_make_tool
def get_effective_tax_rate_tool(year: int) -> float:
    """Return the company’s *effective* (NOT adjusted) tax rate for *year*.

    Args:
        year: Fiscal year (e.g. ``2019``).

    Returns:
        Effective tax rate expressed as a percentage number (e.g. ``21.0``).
    """
    return get_effective_tax_rate(year)


@_make_tool
def get_operating_cash_flow_tool(year: int) -> float:
    """Return Operating Cash Flow (USD-millions) for *year*.

    This tool is irrelevant to the current question but adds realism.

    Args:
        year: Fiscal year.

    Returns:
        Operating Cash Flow expressed in millions of USD.
    """
    return get_operating_cash_flow(year)


###############################################################################
# 🤖  Agent factory                                                           #
###############################################################################

def build_agent(
    model_name: str = "gpt-3.5-turbo-0613",
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> ToolCallingAgent:
    """Instantiate a ToolCallingAgent wired to our finance tools."""

    tool_objs = [
        list_metrics_tool,
        search_metric_tool,
        list_available_years_tool,
        retrieve_metric_value_tool,
        get_effective_tax_rate_tool,   # distractor
        get_operating_cash_flow_tool,  # distractor
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    agent = ToolCallingAgent(
        tools=tool_objs,
        model=model,
        max_steps=12,
        return_full_result=True,
    )
    return agent

###############################################################################
# 🔧  Helper to serialise message history to JSON                              #
###############################################################################

def _serialise_messages(messages: Optional[List[Any]]) -> List[Any]:
    """Convert messages returned by *smolagents* into JSON-serialisable dicts."""

    if not messages:
        return []

    serialised: List[Any] = []
    for msg in messages:
        role = getattr(msg, "role", None)
        content = getattr(msg, "content", None)
        if role is not None and content is not None:
            serialised.append({"role": role, "content": content})
        else:
            serialised.append(str(msg))
    return serialised

###############################################################################
# 🚀  CLI entry-point                                                         #
###############################################################################

def main() -> None:  # noqa: D401 – simple imperative description
    """Run the tool-calling agent on the supplied system prompt."""

    parser = argparse.ArgumentParser(description="Run the financial QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to system prompt text file")
    parser.add_argument("--output", required=True, help="File to write the agent’s final answer")
    parser.add_argument("--output_verbose", required=True, help="JSON file with reasoning & tool-call history")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat model name")
    parser.add_argument("--api_key", default=None, help="OpenAI-style API key")
    parser.add_argument("--api_base", default=None, help="Alternate API base URL")
    args = parser.parse_args()

    # 1️⃣  Load system prompt
    system_prompt = Path(args.system_prompt_file).read_text(encoding="utf-8")

    # 2️⃣  Build and run the agent
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    result = agent.run(system_prompt)

    final_answer = result.output.strip() if hasattr(result, "output") else str(result).strip()

    # 3️⃣  Save outputs
    Path(args.output).write_text(final_answer, encoding="utf-8")

    verbose_payload = {
        "answer": final_answer,
        "messages": _serialise_messages(getattr(result, "messages", None)),
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, ensure_ascii=False, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
