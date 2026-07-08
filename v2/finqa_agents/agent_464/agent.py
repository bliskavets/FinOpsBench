import argparse
import json
from pathlib import Path
from typing import List, Optional, Tuple, Dict

from smolagents.models import OpenAIModel
from smolagents import Tool, ToolCallingAgent
from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Domain-specific helper functions coming from our augmented tool layer
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_all_loans,
    list_payment_level_years,
    get_quarterly_principal_amount,
    list_quarterly_payments,
    describe_payment_schedule,
)

###############################################################################
# 1.  Wrap every raw Python callable with the `@tool` decorator so that the
#     `smolagents` framework can expose it to the LLM for structured tool calls.
###############################################################################


@_make_tool
def list_all_loans_tool() -> List[str]:  # noqa: D401
    """Return the names of **all** loans stored inside the synthetic database."""

    return list_all_loans()


@_make_tool
def list_payment_level_years_tool(loan_name: str, start_year: int, end_year: int) -> List[int]:  # noqa: D401
    """Identify the years in which a new quarterly principal-payment level starts.

    Args:
        loan_name: The full name of the loan (for example, "UK Acquisition Term Loan").
        start_year: The first calendar year of the interval to inspect (inclusive).
        end_year: The last calendar year of the interval to inspect (inclusive).

    Returns:
        A list of integer years (sorted ascending).  The list is empty when the
        loan does not introduce any new payment level inside the specified
        interval.
    """

    return list_payment_level_years(loan_name, start_year, end_year)


@_make_tool
def get_quarterly_principal_amount_tool(loan_name: str, effective_year: int) -> Optional[int]:  # noqa: D401
    """Fetch the quarterly principal amount that *starts* in a given year.

    Args:
        loan_name: The full name of the loan (e.g., "UK Acquisition Term Loan").
        effective_year: The calendar year when the payment level first becomes
            effective.

    Returns:
        The amount (in USD millions) of principal due **each** quarter starting
        that year, or *None* if that year is not a milestone for the loan.
    """

    return get_quarterly_principal_amount(loan_name, effective_year)


# ----------------------  Optional / distraction helpers ---------------------


@_make_tool
def list_quarterly_payments_tool(loan_name: str, start_year: int, end_year: int) -> List[Tuple[str, int]]:  # noqa: D401
    """Return every individual quarterly cash outflow within a period.

    Args:
        loan_name: The exact loan name to query.
        start_year: Beginning of the date window (inclusive).
        end_year: End of the date window (inclusive).

    Returns:
        A list of tuples ``(payment_date_iso, amount_million)`` ordered by date.
    """

    return list_quarterly_payments(loan_name, start_year, end_year)


@_make_tool
def describe_payment_schedule_tool(loan_name: str) -> List[Dict[str, int]]:  # noqa: D401
    """Return the full set of payment-level milestones for the specified loan.

    Args:
        loan_name: Full descriptive name of the loan.

    Returns:
        A list of dictionaries, each containing ``effective_year`` and
        ``quarterly_amount_million``.
    """

    return describe_payment_schedule(loan_name)


###############################################################################
# 2.  Build and configure the `ToolCallingAgent`.
###############################################################################

def build_agent(
    model_name: str = "gpt-3.5-turbo-0613",
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> ToolCallingAgent:
    """Assemble a `ToolCallingAgent` wired to the financial-analysis tools."""

    tools: List[Tool] = [
        list_all_loans_tool,
        list_payment_level_years_tool,
        get_quarterly_principal_amount_tool,
        # optional / distraction tools
        list_quarterly_payments_tool,
        describe_payment_schedule_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tools,
        model=model,
        max_steps=10,
        verbosity_level=20,  # include intermediate reasoning in verbose payload
        return_full_result=True,
    )


###############################################################################
# 3.  CLI entry-point expected by the evaluation harness.
###############################################################################

def main() -> None:  # noqa: D401
    """Run the agent with the supplied system prompt and persist its outputs."""

    parser = argparse.ArgumentParser(description="Execute the finance QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system-prompt text file")
    parser.add_argument("--output", required=True, help="File where the agent's final answer will be written")
    parser.add_argument("--output_verbose", required=True, help="JSON file capturing reasoning & tool calls")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="OpenAI chat-model name")
    parser.add_argument("--api_key", default=None, help="OpenAI API key (if required)")
    parser.add_argument("--api_base", default=None, help="Custom OpenAI base URL (optional)")
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # Read system prompt
    # ------------------------------------------------------------------
    system_prompt: str = Path(args.system_prompt_file).read_text()

    # ------------------------------------------------------------------
    # Run agent
    # ------------------------------------------------------------------
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    agent_result = agent.run(system_prompt)

    # `agent_result.output` holds the model's **final** answer text
    final_answer: str = agent_result.output.strip()

    # ------------------------------------------------------------------
    # Persist outputs
    # ------------------------------------------------------------------
    Path(args.output).write_text(final_answer)

    # Verbose trace – serialise messages for debugging / inspection
    verbose_payload = {
        "output": agent_result.output,
        "messages": [
            m.__dict__ if hasattr(m, "__dict__") else str(m) for m in agent_result.messages  # type: ignore[attr-defined]
        ],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
