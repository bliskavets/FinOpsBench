import argparse
import json
from pathlib import Path
from typing import List, Dict, Optional

# ---------------------------------------------------------------------------
# smolagents imports (LLM + agent framework)
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _make_tool
except ImportError as exc:  # pragma: no cover – the eval runner must have smolagents
    raise ImportError(
        "The 'smolagents' package is required to run the agent. Install it with\n"
        "    pip install smolagents\n"
        "before executing this script."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific helper functions that will be exposed as *tools*
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_company_ids_by_role,
    describe_company,
    get_outstanding_surety_bond,
    total_surety_bonds_for_role,
    get_letters_of_credit,
    round_down_to_nearest_50,
    calculate_ratio,
)

###############################################################################
#                               Tool wrappers                                 #
###############################################################################
# Every wrapper below adds a rich docstring that complies with **smolagents**
# JSON-schema extraction rules (each argument and the return value are fully
# documented).  This eliminates the runtime error observed previously.
###############################################################################


@_make_tool
def list_company_ids_by_role_tool(role: str) -> List[int]:
    """Return all *company_id* values that have the specified *role*.

    Args:
        role: A role label stored in the ``companies`` table – for example
            ``"investee"``, ``"parent"`` or ``"third_party"``.

    Returns:
        A list of integers representing company IDs that carry the given role.
    """

    return list_company_ids_by_role(role)


@_make_tool
def describe_company_tool(company_id: int) -> str:
    """Return a human-readable description for *company_id*.

    Args:
        company_id: Primary-key value from the ``companies`` table.

    Returns:
        A string in the form ``"<Name> (<role>)"``; useful for debugging.
    """

    return describe_company(company_id)


@_make_tool
def get_outstanding_surety_bond_tool(company_id: int, year: int) -> float:
    """Return the outstanding surety-bond amount for one company and year.

    Args:
        company_id: Primary-key value identifying the company.
        year: Calendar year of interest (e.g., 2010).

    Returns:
        Outstanding surety-bond amount expressed in *USD millions*.
    """

    return get_outstanding_surety_bond(company_id, year)


@_make_tool
def total_surety_bonds_for_role_tool(role: str, year: int) -> float:
    """Aggregate surety-bond amounts across all companies that share *role*.

    Args:
        role: Role label (e.g., ``"investee"`` or ``"parent"``).
        year: Calendar year for which to aggregate the amounts.

    Returns:
        The sum of outstanding surety-bond amounts (USD millions) for that role
        in the specified year.
    """

    return total_surety_bonds_for_role(role, year)


@_make_tool
def get_letters_of_credit_tool(year: int) -> float:
    """Return letters-of-credit amount for *year* (distractor data).

    Args:
        year: Calendar year of interest.

    Returns:
        Outstanding letters-of-credit amount expressed in USD millions.
    """

    return get_letters_of_credit(year)


@_make_tool
def round_down_to_nearest_50_tool(amount: float) -> float:
    """Round *amount* **down** to the nearest 50-million increment.

    Args:
        amount: Dollar amount (in millions) to be rounded.

    Returns:
        The rounded amount (still in millions).
    """

    return round_down_to_nearest_50(amount)


@_make_tool
def calculate_ratio_tool(numerator: float, denominator: float, decimals: int = 2) -> float:
    """Divide *numerator* by *denominator* and round the result.

    Args:
        numerator: Value to appear in the numerator of the ratio.
        denominator: Value to appear in the denominator of the ratio.
        decimals: Number of decimal places to round the result to (default 2).

    Returns:
        The computed ratio, rounded to the requested precision.
    """

    return calculate_ratio(numerator, denominator, decimals)

###############################################################################
#                           Agent construction                                #
###############################################################################

def build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Instantiate and return a *ToolCallingAgent* wired to our toolset.

    Args:
        model_name: Identifier for the underlying chat model (e.g., GPT-3.5).
        api_key: API key for the LLM provider (OpenAI-compatible).
        api_base: Optional custom base URL for the API endpoint.

    Returns:
        A configured ``ToolCallingAgent`` ready to solve the task.
    """

    tool_objects = [
        list_company_ids_by_role_tool,
        describe_company_tool,
        get_outstanding_surety_bond_tool,
        total_surety_bonds_for_role_tool,
        get_letters_of_credit_tool,  # distractor – may be ignored by smart agents
        round_down_to_nearest_50_tool,
        calculate_ratio_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    agent = ToolCallingAgent(
        tools=tool_objects,
        model=model,
        max_steps=15,          # generous budget for exploration
        verbosity_level=20,    # capture rich trace for debugging
        return_full_result=True,
    )
    return agent

###############################################################################
#                                CLI entry                                    #
###############################################################################

def main() -> None:  # noqa: D401 – imperative voice preferred
    """Run the LLM agent with the provided system prompt and persist outputs."""

    parser = argparse.ArgumentParser(description="Run the financial QA agent w/ tool calling.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file")
    parser.add_argument("--output", required=True, help="File to write the agent's final answer")
    parser.add_argument("--output_verbose", required=True, help="JSON file capturing reasoning & tool calls")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="OpenAI model name")
    parser.add_argument("--api_key", default=None, help="OpenAI API key")
    parser.add_argument("--api_base", default=None, help="OpenAI compatible base URL (optional)")
    args = parser.parse_args()

    # 1️⃣  Load system prompt
    system_prompt = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build and execute agent
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    agent_result = agent.run(system_prompt)

    final_answer: str = agent_result.output.strip()

    # 3️⃣  Persist outputs
    Path(args.output).write_text(final_answer)

    verbose_payload: Dict[str, str] = {
        "output": final_answer,
        "messages": str(agent_result.messages),
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()