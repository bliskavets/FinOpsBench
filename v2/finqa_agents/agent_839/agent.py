import argparse
import json
from pathlib import Path
from typing import List, Optional, Tuple

# -----------------------------------------------------------------------------
# External dependency – smolagents
# -----------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.tools import tool as make_tool
    from smolagents.models import OpenAIModel
except ImportError as exc:  # pragma: no cover – runtime will supply the package
    raise ImportError(
        "The 'smolagents' package is required. Install it with `pip install smolagents`."
    ) from exc

# -----------------------------------------------------------------------------
# Domain-specific business-logic functions (imported from our tool layer)
# -----------------------------------------------------------------------------
from tools_augmented import (
    list_schedules,
    get_default_schedule_name,
    get_schedule_id,
    get_repayment_amount,
    compare_numbers,
    convert_comparison_to_yes_no,
    get_credit_rating,
)

# -----------------------------------------------------------------------------
# ⚙️  Wrap each Python function with @tool so the LLM can invoke it.
#      smolagents requires **every** argument and the return value to be type-hinted.
# -----------------------------------------------------------------------------

@make_tool
def list_schedules_tool() -> List[str]:
    """Return the names of every debt-repayment schedule in the database."""

    return list_schedules()


@make_tool
def get_default_schedule_name_tool() -> str:
    """Return the name of the schedule that is flagged as the *default* one."""

    return get_default_schedule_name()


@make_tool
def get_schedule_id_tool(schedule_name: str) -> int:
    """Return the internal numeric identifier of a schedule.

    Args:
        schedule_name: Human-readable name of the schedule (e.g. "ConsolidatedDebtSchedule").
    Returns:
        Integer primary-key id corresponding to the provided schedule name.
    """

    return get_schedule_id(schedule_name)


@make_tool
def get_repayment_amount_tool(schedule_id: int, year: str) -> int:
    """Return the principal-repayment amount for a given schedule and year.

    Args:
        schedule_id: Numeric id of the repayment schedule obtained via ``get_schedule_id``.
        year: Fiscal year label (e.g. "2008" or "thereafter").
    Returns:
        Repayment amount in whole dollars.
    """

    return get_repayment_amount(schedule_id, year)


@make_tool
def compare_numbers_tool(num1: int, num2: int) -> str:
    """Compare two integers.

    Args:
        num1: First numeric value.
        num2: Second numeric value.
    Returns:
        A string – "first_greater", "second_greater", or "equal" – indicating
        the comparison result.
    """

    return compare_numbers(num1, num2)


@make_tool
def convert_comparison_to_yes_no_tool(comparison: str) -> str:
    """Convert a symbolic comparison label into a "yes" / "no" answer.

    Args:
        comparison: Output from ``compare_numbers_tool``.
    Returns:
        "yes" if the first number is greater; otherwise "no".
    """

    return convert_comparison_to_yes_no(comparison)


@make_tool
def get_credit_rating_tool(agency: str) -> Tuple[str, str]:
    """Return the credit rating & outlook for a specific agency (auxiliary tool).

    Args:
        agency: Rating agency name, e.g. "Moody's".
    Returns:
        Tuple ``(rating, outlook)``.  Not required for the main task.
    """

    return get_credit_rating(agency)


# -----------------------------------------------------------------------------
# Helper – create the agent wired with the above tools
# -----------------------------------------------------------------------------

def build_agent(
    model_name: str,
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> ToolCallingAgent:
    """Instantiate and return a smolagents ``ToolCallingAgent`` configured with our tools."""

    tools = [
        list_schedules_tool,
        get_default_schedule_name_tool,
        get_schedule_id_tool,
        get_repayment_amount_tool,
        compare_numbers_tool,
        convert_comparison_to_yes_no_tool,
        get_credit_rating_tool,  # noise tool
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    agent = ToolCallingAgent(
        tools=tools,
        model=model,
        max_steps=12,
        verbosity_level=20,  # store full reasoning chain
        return_full_result=True,
    )
    return agent


# -----------------------------------------------------------------------------
# CLI entry-point
# -----------------------------------------------------------------------------

def main() -> None:
    parser = argparse.ArgumentParser(description="Run the Vornado financial QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file")
    parser.add_argument("--output", required=True, help="File where the agent's final answer will be written")
    parser.add_argument("--output_verbose", required=True, help="JSON file capturing full agent log")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="OpenAI model name")
    parser.add_argument("--api_key", default=None, help="OpenAI API key")
    parser.add_argument("--api_base", default=None, help="OpenAI API base URL")
    args = parser.parse_args()

    # 1️⃣  Read system prompt
    system_prompt = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build & invoke agent
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    run_result = agent.run(system_prompt)

    # 3️⃣  Persist outputs
    Path(args.output).write_text(run_result.output.strip())

    # Attempt to serialise messages; fall back to str() if needed
    serialisable_messages = []
    for m in run_result.messages:
        if hasattr(m, "to_dict"):
            try:
                serialisable_messages.append(m.to_dict())
            except Exception:  # pragma: no cover – best-effort serialisation
                serialisable_messages.append(str(m))
        else:
            serialisable_messages.append(str(m))

    verbose_payload = {
        "final_answer": run_result.output.strip(),
        "messages": serialisable_messages,
    }

    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()