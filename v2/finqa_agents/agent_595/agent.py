import argparse
import json
from pathlib import Path
from typing import Optional, List

# ---------------------------------------------------------------------------
# External dependency – smolagents must be available in the execution env
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as make_tool
except ImportError as exc:  # pragma: no cover – evaluator should supply it
    raise ImportError(
        "The 'smolagents' package is required to run the agent.\n"
        "Install it with `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific helper functions (imported from our augmented toolbox)
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_all_commitment_types,
    get_total_commitment_amount,
    get_commitment_expiring_amount_for_year,
    get_years_with_nonzero_expiration,
    get_portfolio_total_expiring_amount_for_year,
)

###############################################################################
# Tool wrappers – expose each helper to the LLM via @tool decorator
###############################################################################


@make_tool
def list_all_commitment_types_tool() -> List[str]:
    """Return every commitment category stored in the financial database."""

    return list_all_commitment_types()


@make_tool
def get_total_commitment_amount_tool(commitment_type: str) -> float:
    """Return the aggregate (all-years) dollar amount for a commitment.

    Args:
        commitment_type: Exact name of the commitment category (case-insensitive),
            e.g. "standby letters of credit".

    Returns:
        Total undiscounted amount (USD) associated with *commitment_type*.
    """

    return get_total_commitment_amount(commitment_type)


@make_tool
def get_commitment_expiring_amount_for_year_tool(commitment_type: str, year: int) -> float:
    """Return how much of *commitment_type* is scheduled to expire in *year*.

    Args:
        commitment_type: Exact name of the commitment category (case-insensitive).
        year: Calendar year of interest (e.g. 2013).

    Returns:
        Dollar amount (USD) expiring in the specified year.
    """

    return get_commitment_expiring_amount_for_year(commitment_type, year)


@make_tool
def get_years_with_nonzero_expiration_tool(commitment_type: str) -> List[int]:
    """List every year in which *commitment_type* has a non-zero expiry.

    Args:
        commitment_type: Exact name of the commitment category.

    Returns:
        A sorted list of calendar years with non-zero scheduled expirations.
    """

    return get_years_with_nonzero_expiration(commitment_type)


@make_tool
def get_portfolio_total_expiring_amount_for_year_tool(year: int) -> float:
    """Return the portfolio-wide dollar amount expiring in *year*.

    Args:
        year: Calendar year of interest (e.g. 2013).

    Returns:
        Aggregate amount (USD) across *all* commitment categories expiring in that year.
    """

    return get_portfolio_total_expiring_amount_for_year(year)


###############################################################################
# Helper – assemble a ToolCallingAgent instance
###############################################################################

def build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Construct and return a smolagents.ToolCallingAgent wired to all tools."""

    tools = [
        list_all_commitment_types_tool,
        get_total_commitment_amount_tool,
        get_commitment_expiring_amount_for_year_tool,
        get_years_with_nonzero_expiration_tool,
        get_portfolio_total_expiring_amount_for_year_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    agent = ToolCallingAgent(
        tools=tools,
        model=model,
        max_steps=12,  # ample for a 2-hop solution
        verbosity_level=20,
        return_full_result=True,
    )
    return agent


###############################################################################
# CLI entry-point
###############################################################################

def main():
    """Run the LLM agent on the supplied system prompt and persist its answer."""

    parser = argparse.ArgumentParser(description="Execute the financial QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system-prompt text file")
    parser.add_argument("--output", required=True, help="File where the agent's final answer will be written")
    parser.add_argument("--output_verbose", required=True, help="JSON file capturing the full agent trace")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="OpenAI chat-model name")
    parser.add_argument("--api_key", default=None, help="OpenAI API key (env var override works too)")
    parser.add_argument("--api_base", default=None, help="Custom OpenAI base URL if using a proxy")
    args = parser.parse_args()

    # 1️⃣  Load the system prompt
    system_prompt = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build & invoke the agent
    agent = build_agent(args.model_name, args.api_key, args.api_base)
    result = agent.run(system_prompt)
    final_answer = result.output.strip()

    # 3️⃣  Persist artefacts
    Path(args.output).write_text(final_answer)

    verbose_payload = {
        "answer": final_answer,
        "messages": result.messages,
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, default=str, indent=2))


if __name__ == "__main__":
    main()
