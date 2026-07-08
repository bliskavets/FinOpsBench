import argparse
import json
from pathlib import Path
from typing import List, Tuple, Dict, Any, Optional

# ---------------------------------------------------------------------------
# External dependency – smolagents must be available in the evaluation env.
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _make_tool
except ImportError as exc:  # pragma: no cover – present during evaluation
    raise ImportError(
        "The 'smolagents' package is required to run the agent. "
        "Install it with `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Import domain-specific helpers (from tools_augmented.py)
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_quarters_for_year,
    get_quarter_date_range,
    get_total_shares_repurchased,
    list_employee_attested_events,
    sum_attested_shares,
    get_employee_names,                # ⇢ distraction
    get_average_price_by_month,        # ⇢ distraction
)

###############################################################################
# 1.  Wrap helper functions as *tools* so the LLM can call them
###############################################################################


@_make_tool
def list_quarters_for_year_tool(year: int) -> List[str]:  # noqa: D401
    """Return quarter labels (e.g. ["Q1 2007", …]) belonging to *year*."""
    return list_quarters_for_year(year)


@_make_tool
def get_quarter_date_range_tool(quarter_label: str) -> Tuple[str, str]:  # noqa: D401
    """Return the (start_date, end_date) ISO strings for *quarter_label*."""
    return get_quarter_date_range(quarter_label)


@_make_tool
def get_total_shares_repurchased_tool(start_date: str, end_date: str) -> int:  # noqa: D401
    """Return the total shares repurchased between *start_date* and *end_date*."""
    return get_total_shares_repurchased(start_date, end_date)


@_make_tool
def get_total_employee_attested_shares_tool(quarter_label: str) -> int:  # noqa: D401
    """Sum all employee-attested shares recorded for *quarter_label*."""
    events = list_employee_attested_events(quarter_label)
    return sum_attested_shares(events)

###############################################################################
# Supplementary / noise tools (not needed for optimal path)
###############################################################################


@_make_tool
def get_employee_names_tool() -> List[str]:  # noqa: D401
    """Return the names of all employees (distractor)."""
    return get_employee_names()


@_make_tool
def get_average_price_by_month_tool(year: int, month: int) -> float:  # noqa: D401
    """Return average price paid in *month*/*year* (distractor)."""
    return get_average_price_by_month(year, month)

###############################################################################
# 2.  Factory – build a ToolCallingAgent wired to our toolset
###############################################################################

def _build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    all_tools = [
        list_quarters_for_year_tool,
        get_quarter_date_range_tool,
        get_total_shares_repurchased_tool,
        get_total_employee_attested_shares_tool,
        # distractors
        get_employee_names_tool,
        get_average_price_by_month_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=all_tools,
        model=model,
        max_steps=10,
        verbosity_level=20,
        return_full_result=True,
    )

###############################################################################
# 3.  CLI entry-point
###############################################################################

def _serialisable_messages(messages: List[Any]) -> List[Any]:
    """Convert *messages* into a JSON-serialisable form."""
    serialised = []
    for m in messages:
        if isinstance(m, dict):
            serialised.append(m)
        else:
            # Fall back to public attributes or string representation
            serialised.append(getattr(m, "__dict__", str(m)))
    return serialised


def main() -> None:  # noqa: D401
    """Run the agent and persist both the answer and a verbose trace."""

    parser = argparse.ArgumentParser(description="Execute the Union Pacific QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat model ID to use")
    parser.add_argument("--api_key", default=None, help="Provider API key (if required)")
    parser.add_argument("--api_base", default=None, help="Custom API base URL (optional)")
    parser.add_argument("--output", required=True, help="File path for the agent's final answer")
    parser.add_argument(
        "--output_verbose",
        required=True,
        help="JSON file capturing the agent's reasoning trace & tool calls",
    )
    args = parser.parse_args()

    # 1️⃣  Read system prompt
    system_prompt = Path(args.system_prompt_file).read_text(encoding="utf-8")

    # 2️⃣  Build & run agent
    agent = _build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    result = agent.run(system_prompt)

    # 3️⃣  Persist the concise answer
    Path(args.output).write_text(result.output.strip(), encoding="utf-8")

    # 4️⃣  Persist a verbose artefact that is JSON-serialisable
    verbose_payload: Dict[str, Any] = {
        "output": result.output,
        "messages": _serialisable_messages(result.messages),
        "tool_calls": result.tool_calls,
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, ensure_ascii=False, indent=2))


if __name__ == "__main__":  # pragma: no cover
    main()