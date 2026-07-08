import argparse
import json
from pathlib import Path
from typing import List, Tuple, Optional

# ---------------------------------------------------------------------------
# External dependency: smolagents
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent, tool  # type: ignore
    from smolagents.models import OpenAIModel  # type: ignore
except ImportError as exc:  # pragma: no cover
    raise ImportError(
        "The 'smolagents' package is required. Install it with `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific python functions (our actual tools)
# ---------------------------------------------------------------------------
from tools_augmented import (
    get_available_years,
    get_beginning_balance,
    get_ending_balance,
    get_tax_benefit_balance,
    list_tax_benefit_movements,
    compute_net_movement,
    get_tax_expense_components,  # noise / distractor
)

# ---------------------------------------------------------------------------
# Wrap each python function in a smolagents.tool so it can be called by the LLM
# ---------------------------------------------------------------------------


@tool
def get_available_years_tool() -> List[int]:
    """Return every fiscal year for which any unrecognised-tax-benefit data exist."""

    return get_available_years()


@tool
def get_beginning_balance_tool(year: int) -> float:
    """Beginning (1 January) balance of unrecognised tax benefits.

    Args:
        year (int): Fiscal year for which to fetch the opening balance (e.g., 2007).

    Returns:
        float: Balance in millions of USD.
    """

    return get_beginning_balance(year)


@tool
def get_ending_balance_tool(year: int) -> float:
    """Ending (31 December) balance of unrecognised tax benefits.

    Args:
        year (int): Fiscal year for which to fetch the closing balance.

    Returns:
        float: Balance in millions of USD.
    """

    return get_ending_balance(year)


@tool
def get_tax_benefit_balance_tool(year: int, period: str) -> float:
    """Balance of unrecognised tax benefits for a given year/period.

    Args:
        year (int): Fiscal year (e.g., 2007).
        period (str): Either ``"beginning"`` or ``"ending"``.

    Returns:
        float: Balance in millions of USD.
    """

    return get_tax_benefit_balance(year, period)


@tool
def list_tax_benefit_movements_tool(year: int) -> List[Tuple[str, float]]:
    """List reconciliation line-items for a fiscal year.

    Args:
        year (int): Fiscal year (e.g., 2007).

    Returns:
        List[Tuple[str, float]]: Each tuple contains (description, amount in millions).
    """

    return list_tax_benefit_movements(year)


@tool
def compute_net_movement_tool(year: int) -> float:
    """Net change (sum of movements) in unrecognised tax benefits for a year.

    Args:
        year (int): Fiscal year (e.g., 2007).

    Returns:
        float: Net change in millions of USD.
    """

    return compute_net_movement(year)


# --------------------------- Noise / distraction tool ----------------------


@tool
def get_tax_expense_components_tool(year: int) -> Tuple[float, float]:
    """Current and deferred income-tax expense (irrelevant to main task).

    Args:
        year (int): Fiscal year.

    Returns:
        Tuple[float, float]: (current expense, deferred expense) in millions.
    """

    return get_tax_expense_components(year)


# List of tool objects that the agent is allowed to invoke.
TOOLS = [
    get_available_years_tool,
    get_beginning_balance_tool,
    get_ending_balance_tool,
    get_tax_benefit_balance_tool,
    list_tax_benefit_movements_tool,
    compute_net_movement_tool,
    get_tax_expense_components_tool,  # deliberately included noise
]


# ---------------------------------------------------------------------------
# Helper: build the smolagents ToolCallingAgent
# ---------------------------------------------------------------------------

def build_agent(
    model_name: str = "gpt-3.5-turbo-0613",
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> ToolCallingAgent:
    """Instantiate and return a ToolCallingAgent wired to our tools."""

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    agent = ToolCallingAgent(
        tools=TOOLS,
        model=model,
        max_steps=10,          # bounded but ample
        verbosity_level=20,    # high verbosity aids debugging
        return_full_result=True,
    )
    return agent


# ---------------------------------------------------------------------------
# CLI entry-point – orchestrates everything
# ---------------------------------------------------------------------------

def main() -> None:
    """Execute the LLM agent on the supplied system prompt and persist outputs."""

    parser = argparse.ArgumentParser(description="Run the financial QA agent with tool support.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to system-prompt text file")
    parser.add_argument("--output", required=True, help="File to write the agent's final answer to")
    parser.add_argument(
        "--output_verbose", required=True, help="JSON file capturing the agent's reasoning & tool-call history"
    )
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="OpenAI chat-model name")
    parser.add_argument("--api_key", default=None, help="OpenAI API key")
    parser.add_argument("--api_base", default=None, help="Custom OpenAI API base URL, if any")
    args = parser.parse_args()

    # 1️⃣  Read the system prompt
    system_prompt: str = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build and invoke the agent
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    agent_result = agent.run(system_prompt)

    # The smolagents Result object's .output holds the final answer string
    final_answer: str = str(agent_result.output).strip()

    # 3️⃣  Persist results
    Path(args.output).write_text(final_answer)

    verbose_payload = {
        "answer": final_answer,
        "messages": [
            m.model_dump() if hasattr(m, "model_dump") else str(m)
            for m in agent_result.messages
        ],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
