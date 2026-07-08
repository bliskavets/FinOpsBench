import argparse
import json
from pathlib import Path
from typing import List, Optional

# ---------------------------------------------------------------------------
# Third-party dependency: smolagents
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _make_tool  # decorator that converts
except ImportError as exc:  # pragma: no cover – eval env should provide it
    raise ImportError(
        "The 'smolagents' package is required but not installed. "
        "Install it via `pip install smolagents` before running agent.py"
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific helpers imported from our augmented toolset
# ---------------------------------------------------------------------------
import tools_augmented as ta  # noqa: E402  (import after smolagents)

###############################################################################
#                         Lightweight wrapper functions
# ---------------------------------------------------------------------------
# We expose *wrappers* around the underlying helpers from tools_augmented so
# that each tool has a clean, well-structured Google-style docstring.  The
# smolagents JSON-schema generator relies on these docstrings in order to
# build the function signature that the LLM can call.
###############################################################################


@_make_tool
def get_company_id_tool(company_name: str) -> int:
    """Return the numeric identifier of a company.

    Args:
        company_name: The full legal name of the company (case-insensitive).

    Returns:
        An integer representing the unique *company_id*.
    """
    return ta.get_company_id(company_name)


@_make_tool
def get_retirement_plan_ids_tool(company_id: int, plan_type: str | None = None) -> List[int]:
    """List retirement-plan IDs that belong to a company.

    Args:
        company_id: Numeric identifier of the company obtained via
            ``get_company_id_tool``.
        plan_type: Optional textual filter such as ``"401k"`` or ``"Pension"``.
            When supplied, only plans of that type are returned.

    Returns:
        A list of integer *plan_id* values that satisfy the criteria.  The list
        can be empty if the company has no such plans.
    """
    return ta.get_retirement_plan_ids(company_id, plan_type)


@_make_tool
def get_quarterly_contributions_tool(plan_id: int, year: int) -> List[int]:
    """Fetch the four quarterly contribution amounts for a plan and year.

    Args:
        plan_id: Numeric identifier of the retirement plan.
        year: Fiscal year (e.g., ``2002``).

    Returns:
        A list containing **exactly four** integers denoting the contribution
        amounts (in whole dollars) for quarters Q1-Q4, in chronological order.
    """
    return ta.get_quarterly_contributions(plan_id, year)


@_make_tool
def calculate_percentage_change_tool(old_value: int | float, new_value: int | float) -> float:
    """Compute the percentage change from *old_value* to *new_value*.

    Args:
        old_value: The baseline value.
        new_value: The value to compare against the baseline.

    Returns:
        The percentage change calculated as ``((new_value − old_value) / old_value) × 100``.
    """
    return ta.calculate_percentage_change(old_value, new_value)


###############################################################################
#                           Agent factory function
###############################################################################

def build_agent(
    model_name: str = "gpt-3.5-turbo-0613",
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> ToolCallingAgent:
    """Create and configure the ToolCallingAgent with our finance-domain tools."""

    tool_objs = [
        get_company_id_tool,
        get_retirement_plan_ids_tool,
        get_quarterly_contributions_tool,
        calculate_percentage_change_tool,
    ]

    llm = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tool_objs,
        model=llm,
        max_steps=12,          # optimal path needs ~4–5; leave head-room
        verbosity_level=1,     # concise console output
        return_full_result=True,
    )


###############################################################################
#                             CLI entry point
###############################################################################

def main() -> None:  # noqa: D401 – simple command-line interface
    """Run the LLM agent on the supplied system prompt and save its outputs."""

    parser = argparse.ArgumentParser(description="Run the financial-analysis agent")
    parser.add_argument(
        "--system_prompt_file",
        required=True,
        help="Path to the text file that contains the system prompt",
    )
    parser.add_argument(
        "--output",
        required=True,
        help="File where the agent's *final* answer (just the value) will be written",
    )
    parser.add_argument(
        "--output_verbose",
        required=True,
        help="JSON file that will store the agent's reasoning trace",
    )
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat model name")
    parser.add_argument("--api_key", default=None, help="OpenAI API key (if needed)")
    parser.add_argument("--api_base", default=None, help="OpenAI API base URL (optional)")

    args = parser.parse_args()

    system_prompt = Path(args.system_prompt_file).read_text()

    # -------------------------------------------------------------------
    # Build & run the agent
    # -------------------------------------------------------------------
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)

    agent_result = agent.run(system_prompt)  # ToolCallingAgentResult
    answer_str: str = agent_result.output.strip()

    # -------------------------------------------------------------------
    # Persist outputs
    # -------------------------------------------------------------------
    Path(args.output).write_text(answer_str)

    # Save verbose JSON (messages, intermediate tool calls, etc.)
    verbose_payload = {
        "final_answer": answer_str,
        "messages": [
            m.to_dict() if hasattr(m, "to_dict") else str(m) for m in agent_result.messages
        ],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()