import argparse
import json
from pathlib import Path
from typing import List, Optional

# ---------------------------------------------------------------------------
# External dependency: *smolagents*
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as make_tool
except ImportError as exc:  # pragma: no cover
    raise ImportError(
        "The 'smolagents' package is required to run the agent. Install it via\n        `pip install smolagents` before execution."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific Python helpers (actual business logic lives here)
# ---------------------------------------------------------------------------
from tools_augmented import (
    get_yearly_rental_payment,
    list_year_labels_for_period,
    get_total_payment_for_period,
    get_overall_future_total,
    describe_payment_period,
    get_fx_rate,
)

# ---------------------------------------------------------------------------
# Wrap helpers into *smolagents* Tool objects
# ---------------------------------------------------------------------------

@make_tool
def get_yearly_rental_payment_tool(year_label: str) -> int:
    """Return the future minimum rental payment (in thousands of USD) for one label.

    Args:
        year_label: Calendar year such as "2011" **or** the special label
            "thereafter".

    Returns:
        The committed amount (in *thousands* of USD) for the requested label.
    """
    return get_yearly_rental_payment(year_label)


@make_tool
def list_year_labels_for_period_tool(period_name: str) -> List[str]:
    """List the year-labels that compose a given logical reporting period.

    Args:
        period_name: Name of the logical period (e.g. "next_24_months").

    Returns:
        A list of year-labels (strings) that belong to the period, ordered
        ascending.
    """
    return list_year_labels_for_period(period_name)


@make_tool
def get_total_payment_for_period_tool(period_name: str) -> int:
    """Return the *pre-computed* aggregate payment for a period, if available.

    Args:
        period_name: The logical period whose total you want, such as
            "future_total" or "next_24_months".

    Returns:
        Total future minimum rental payments (in thousands of USD) for the
        period.  Raises *ValueError* if no summary is stored.
    """
    return get_total_payment_for_period(period_name)


@make_tool
def get_overall_future_total_tool() -> int:
    """Return the grand total of *all* future minimum rental payments.

    Returns:
        Amount (in thousands of USD) representing the total future minimum
        rental payments disclosed by the company.
    """
    return get_overall_future_total()


# -------------------------- Distractor tools ------------------------------ #
@make_tool
def describe_payment_period_tool(period_name: str) -> str:
    """Provide the human-readable description of a logical period.

    Args:
        period_name: Name of the period, e.g. "next_24_months".

    Returns:
        Free-text description stored in the database.
    """
    return describe_payment_period(period_name)


@make_tool
def get_fx_rate_tool(currency_code: str) -> float:
    """Return the most recent FX rate for a given ISO currency code.

    Args:
        currency_code: Three-letter ISO currency code (e.g. "EUR").

    Returns:
        Spot rate expressed as USD per unit of foreign currency.  (This is a
        distractor and **not** needed for solving the task.)
    """
    return get_fx_rate(currency_code)


# ---------------------------------------------------------------------------
# Helper: build the ToolCallingAgent instance
# ---------------------------------------------------------------------------

def build_agent(model_name: str,
                api_key: Optional[str] = None,
                api_base: Optional[str] = None) -> ToolCallingAgent:
    """Create a ToolCallingAgent wired up with the domain tools."""

    tool_objects = [
        get_yearly_rental_payment_tool,
        list_year_labels_for_period_tool,
        get_total_payment_for_period_tool,
        get_overall_future_total_tool,
        describe_payment_period_tool,  # distractor
        get_fx_rate_tool,              # distractor
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tool_objects,
        model=model,
        max_steps=10,
        verbosity_level=20,  # record reasoning chain for debugging
        return_full_result=True,
    )


# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------

def main() -> None:  # noqa: D401
    """Run the LLM agent with the provided system prompt and store its outputs."""

    parser = argparse.ArgumentParser(description="Execute the financial-analysis agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system-prompt text file.")
    parser.add_argument("--output", required=True, help="File to write the agent's *final* answer.")
    parser.add_argument("--output_verbose", required=True, help="JSON file capturing the full agent trace.")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="OpenAI chat model ID.")
    parser.add_argument("--api_key", default=None, help="OpenAI API key (if needed).")
    parser.add_argument("--api_base", default=None, help="OpenAI API base URL (optional).")
    args = parser.parse_args()

    # 1️⃣  Load system prompt
    system_prompt: str = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build and run agent
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    agent_result = agent.run(system_prompt)

    # 3️⃣  Persist outputs
    Path(args.output).write_text(agent_result.output.strip())

    # Save verbose trace (tool calls + messages)
    verbose_payload = {
        "final_output": agent_result.output,
        "messages": [m.model_dump() if hasattr(m, "model_dump") else str(m) for m in agent_result.messages],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
