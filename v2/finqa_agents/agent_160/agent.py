import argparse
import json
from pathlib import Path
from typing import Optional, List

# ---------------------------------------------------------------------------
# smolagents dependencies
# ---------------------------------------------------------------------------
try:
    from smolagents.models import OpenAIModel
    from smolagents import ToolCallingAgent
    from smolagents.tools import tool as _make_tool
except ImportError as exc:  # pragma: no cover
    raise ImportError(
        "The 'smolagents' package is required to run this agent. Install it via 'pip install smolagents'."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific helpers that power the tools
# ---------------------------------------------------------------------------
from tools_augmented import (
    get_net_revenue,
    get_variance_component_id,
    get_variance_amount_by_id,
    compute_difference,
    compute_percentage,
    # optional / distracting utilities
    list_all_variance_components,
    get_revenue_breakdown,
    get_department_total_expense,
    get_component_variances_for_period,
)

###############################################################################
#  Tool wrappers
# -------------------------------------------------------------------------
#  IMPORTANT: smolagents parses the docstring of each tool function to build
#  the JSON schema that is sent to the model.  Therefore every argument **must**
#  be documented in an "Args:" section and the return value in a "Returns:" 
#  section, otherwise a DocstringParsingException will be raised.
###############################################################################

@_make_tool
def get_net_revenue_tool(year: int) -> float:
    """Return the company\'s net revenue for *year*.

    Args:
        year: Fiscal year for which to fetch net revenue (e.g. ``2006``).

    Returns:
        Net revenue expressed in **millions** of U.S. dollars for the
        specified fiscal year.
    """
    return get_net_revenue(year)


@_make_tool
def get_variance_component_id_tool(component_name: str) -> int:
    """Look up the internal numeric identifier for a variance component.

    Args:
        component_name: Name of the variance component (case-insensitive), for
            example ``"fuel recovery"``.

    Returns:
        Integer ID that uniquely identifies the variance component inside the
        database.
    """
    return get_variance_component_id(component_name)


@_make_tool
def get_variance_amount_by_id_tool(component_id: int, start_year: int, end_year: int) -> float:
    """Return the variance amount for *component_id* between two years.

    Args:
        component_id: Numeric identifier of the variance component (see
            ``get_variance_component_id_tool``).
        start_year: Beginning of the comparison period (e.g. ``2006``).
        end_year:   End of the comparison period (e.g. ``2007``).

    Returns:
        Amount of the variance **in millions of dollars** recorded for the
        specified component between the two fiscal years.
    """
    return get_variance_amount_by_id(component_id, start_year, end_year)


@_make_tool
def compute_difference_tool(later_value: float, earlier_value: float) -> float:
    """Compute a simple arithmetic difference.

    Args:
        later_value: Numerical value representing the later period.
        earlier_value: Numerical value representing the earlier period.

    Returns:
        The result of ``later_value − earlier_value``.
    """
    return compute_difference(later_value, earlier_value)


@_make_tool
def compute_percentage_tool(part: float, whole: float) -> float:
    """Calculate what percentage *part* is of *whole*.

    Args:
        part: Numerator value.
        whole: Denominator value (must not be zero).

    Returns:
        ``(part / whole) × 100`` expressed as a floating-point percentage.
    """
    return compute_percentage(part, whole)

# ---------------------------------------------------------------------------
#  Auxiliary / distracting tools (not required for the optimal solution).   
# ---------------------------------------------------------------------------
@_make_tool
def list_all_variance_components_tool() -> List[str]:
    """List all variance component names available in the database.

    Returns:
        A list of strings, each the name of a variance component.
    """
    return list_all_variance_components()


@_make_tool
def get_revenue_breakdown_tool(year: int) -> list:
    """Break down revenue by source (for exploration / distraction).

    Args:
        year: Fiscal year for which to fetch the breakdown.

    Returns:
        A list of ``(source, amount)`` tuples where *amount* is in millions of
        dollars.
    """
    return get_revenue_breakdown(year)


@_make_tool
def get_department_total_expense_tool(year: int) -> float:
    """Total departmental expenses for *year* (irrelevant to the task).

    Args:
        year: Fiscal year of interest.

    Returns:
        Aggregate departmental expenses for that year, in millions of dollars.
    """
    return get_department_total_expense(year)


@_make_tool
def get_component_variances_for_period_tool(start_year: int, end_year: int) -> list:
    """Return all variance components and their amounts for a year range.

    Args:
        start_year: Beginning year of the comparison period.
        end_year:   Ending year of the comparison period.

    Returns:
        A list of ``(component_name, amount)`` tuples covering the specified
        period.
    """
    return get_component_variances_for_period(start_year, end_year)

# Consolidated list of tool objects
TOOLS = [
    get_net_revenue_tool,
    get_variance_component_id_tool,
    get_variance_amount_by_id_tool,
    compute_difference_tool,
    compute_percentage_tool,
    # extras
    list_all_variance_components_tool,
    get_revenue_breakdown_tool,
    get_department_total_expense_tool,
    get_component_variances_for_period_tool,
]

# ---------------------------------------------------------------------------
#  Build agent
# ---------------------------------------------------------------------------

def build_agent(model_name: str, api_key: Optional[str] = None, api_base: Optional[str] = None) -> ToolCallingAgent:
    """Instantiate a ToolCallingAgent wired to the finance-domain tools.

    Args:
        model_name: Name/id of the chat model (e.g. ``"gpt-3.5-turbo-0613"``).
        api_key:    API key for the LLM provider (if required).
        api_base:   Alternate base URL for the API (optional).

    Returns:
        A ``ToolCallingAgent`` ready for inference.
    """
    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=TOOLS,
        model=model,
        max_steps=12,
        verbosity_level=20,
        return_full_result=True,
    )

# ---------------------------------------------------------------------------
#  CLI entry-point used by the evaluation harness
# ---------------------------------------------------------------------------

def main() -> None:  # noqa: D401 – simple CLI wrapper
    """Run the agent using the provided system prompt and save outputs."""

    parser = argparse.ArgumentParser(description="Run the QA agent with tool usage.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file")
    parser.add_argument("--output", required=True, help="File where the agent's final answer will be written")
    parser.add_argument(
        "--output_verbose",
        required=True,
        help="JSON file that will store the agent's reasoning & tool-call history",
    )
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat model name")
    parser.add_argument("--api_key", default=None, help="OpenAI API key (if not set in env)")
    parser.add_argument("--api_base", default=None, help="Alternate API base URL (Azure, etc.)")
    args = parser.parse_args()

    # 1️⃣  Load system prompt
    system_prompt = Path(args.system_prompt_file).read_text(encoding="utf-8")

    # 2️⃣  Build & run the agent
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    agent_result = agent.run(system_prompt)

    # Extract final answer (agent_result.output already stripped of tool JSON)
    final_answer: str = agent_result.output.strip() if hasattr(agent_result, "output") else str(agent_result).strip()

    # 3️⃣  Persist outputs
    Path(args.output).write_text(final_answer, encoding="utf-8")

    # The agent_result includes a .messages list we can serialise for debugging
    messages_serialised: List = []
    for m in agent_result.messages:
        # smolagents Message objects expose .model_dump() when pydantic-based
        if hasattr(m, "model_dump"):
            messages_serialised.append(m.model_dump())
        else:
            messages_serialised.append(str(m))

    verbose_payload = {
        "answer": final_answer,
        "messages": messages_serialised,
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
