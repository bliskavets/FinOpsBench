import argparse
import json
from pathlib import Path
from typing import Optional, List

# ---------------------------------------------------------------------------
# External dependencies (smolagents)
# ---------------------------------------------------------------------------
try:
    from smolagents.models import OpenAIModel
    from smolagents import ToolCallingAgent
    from smolagents.tools import tool as _make_tool
except ImportError as exc:  # pragma: no cover – expected in eval environment
    raise ImportError(
        "The 'smolagents' package is required to run the agent. "
        "Install it via `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific primitives imported from our augmented toolset
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_businesses as _list_businesses,
    get_metric_millions as _get_metric_millions,
    million_to_dollar as _million_to_dollar,
    get_active_revenue_total as _get_active_revenue_total,  # distractor
)

###############################################################################
# Wrapper functions exposed to the LLM via the @tool decorator
###############################################################################

@_make_tool
def list_businesses_tool(status: str = "all") -> List[str]:
    """Return the names of the company’s businesses filtered by *status*.

    Args:
        status (str): "active", "discontinued" or "all" (default).

    Returns:
        List[str]: A list containing the business names that match the filter.
    """
    return _list_businesses(status=status)


@_make_tool
def get_metric_millions_tool(business_name: str, year: int, metric: str = "pretax_loss") -> float:
    """Fetch a numeric *metric* (in millions of USD) for a business/year.

    Args:
        business_name (str): The business to query (case sensitive).
        year (int): Fiscal year (e.g. 2001).
        metric (str): Either "pretax_loss" (default) or "revenue".

    Returns:
        float: The requested value, expressed in millions of US dollars.
    """
    return _get_metric_millions(business_name, year, metric)  # type: ignore[arg-type]


@_make_tool
def million_to_dollar_tool(amount_in_millions: float) -> int:
    """Convert a value given in millions of dollars to **dollars** (integer).

    Args:
        amount_in_millions (float): Amount expressed in *millions* of US$.

    Returns:
        int: Equivalent amount in plain dollars. Example: 27.0 → 27000000.
    """
    return _million_to_dollar(amount_in_millions)


# ------------------------- Distractor (not necessary) -----------------------
@_make_tool
def get_active_revenue_total_tool(year: int) -> float:
    """Aggregate revenue (in millions) for all **active** businesses.

    This helper is *not* needed to solve the main task but is provided as an
    additional capability.

    Args:
        year (int): Fiscal year.

    Returns:
        float: Total active-business revenue for the given year, in millions.
    """
    return _get_active_revenue_total(year)


###############################################################################
# Factory that assembles a ready-to-run ToolCallingAgent
###############################################################################

def build_agent(
    model_name: str = "gpt-3.5-turbo-0613",
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> ToolCallingAgent:
    """Construct a ToolCallingAgent wired to the domain tools."""

    tools = [
        list_businesses_tool,
        get_metric_millions_tool,
        million_to_dollar_tool,
        get_active_revenue_total_tool,  # noise
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    agent = ToolCallingAgent(
        tools=tools,
        model=model,
        max_steps=10,
        verbosity_level=0,
        return_full_result=True,
    )
    return agent


###############################################################################
# CLI entry-point
###############################################################################

def main() -> None:
    parser = argparse.ArgumentParser(description="Run the financial QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to system prompt text file")
    parser.add_argument("--output", required=True, help="File to write the agent's final answer")
    parser.add_argument("--output_verbose", required=True, help="JSON file to dump full agent run details")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat model name")
    parser.add_argument("--api_key", default=None, help="OpenAI API key (env var can also be used)")
    parser.add_argument("--api_base", default=None, help="OpenAI API base URL (optional)")
    args = parser.parse_args()

    # 1️⃣  Read system prompt
    system_prompt = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build & run agent
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    run_result = agent.run(system_prompt)

    # 3️⃣  Persist outputs
    Path(args.output).write_text(str(run_result.output).strip())

    # Dump everything (messages, tool calls, etc.) for later debugging
    verbose_payload = {
        "output": run_result.output,
        "messages": [
            m.model_dump() if hasattr(m, "model_dump") else str(m) for m in run_result.messages
        ],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
