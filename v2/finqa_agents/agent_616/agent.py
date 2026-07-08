import argparse
import json
from pathlib import Path
from typing import List, Dict, Optional

# ----------------------------------------------------------------------------
# Third-party dependency:  smolagents
# ----------------------------------------------------------------------------
try:
    from smolagents.tools import tool as _make_tool
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
except ImportError as exc:  # pragma: no cover
    raise ImportError(
        "The 'smolagents' package is required. Install it via  pip install smolagents"
    ) from exc

# ----------------------------------------------------------------------------
# Domain-specific helper functions (our *real* business-logic)
# ----------------------------------------------------------------------------
from tools_augmented import (
    list_lease_categories,
    get_commitment_amount_for_year_and_category,
    get_total_operating_lease_commitments,
    list_debt_securities,
    get_outstanding_amount_for_security,
)

###############################################################################
#                               TOOL WRAPPERS                                #
###############################################################################
# NOTE:  smolagents parses Google-style docstrings.  Therefore every argument
# must be documented under an "Args:" section so that JSON schemas are built
# successfully.


@_make_tool
def list_lease_categories_tool() -> List[str]:
    """Return every lease-category name used in the operating-lease tables.

    Returns:
        List[str]: A list such as ["Office", "Equipment", "Vehicles"].
    """

    return list_lease_categories()


@_make_tool
def get_commitment_amount_for_year_and_category_tool(year: str, category_name: str) -> float:
    """Return commitment amount (in millions) for a given year & category.

    Args:
        year (str): Either a four-digit year like "2017" or the literal
            string "thereafter".
        category_name (str): One of the names returned by
            ``list_lease_categories_tool``.

    Returns:
        float: Commitment amount expressed in millions of USD.
    """

    return get_commitment_amount_for_year_and_category(year, category_name)


@_make_tool
def get_total_operating_lease_commitments_tool() -> float:
    """Return the grand total of future minimum operating-lease commitments.

    Returns:
        float: Total commitments across all years & categories (millions USD).
    """

    return get_total_operating_lease_commitments()


# --------------------------- Distractor tools ------------------------------ #


@_make_tool
def list_debt_securities_tool() -> List[Dict]:
    """Return summary descriptors for each outstanding debt security.

    Returns:
        List[Dict]: Each dict contains keys ``security_id``, ``description``,
        ``coupon`` and ``maturity_year``.
    """

    return list_debt_securities()


@_make_tool
def get_outstanding_amount_for_security_tool(security_id: int) -> float:
    """Return the outstanding principal for a specific debt security.

    Args:
        security_id (int): Identifier obtained from
            ``list_debt_securities_tool``.

    Returns:
        float: Outstanding amount in millions of USD.
    """

    return get_outstanding_amount_for_security(security_id)


###############################################################################
#                                AGENT BUILDER                               #
###############################################################################

def build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Instantiate a ToolCallingAgent wired to the wrappers above."""

    tool_set = [
        list_lease_categories_tool,
        get_commitment_amount_for_year_and_category_tool,
        get_total_operating_lease_commitments_tool,
        list_debt_securities_tool,
        get_outstanding_amount_for_security_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    agent = ToolCallingAgent(
        tools=tool_set,
        model=model,
        max_steps=12,
        verbosity_level=1,
        return_full_result=True,
    )
    return agent


###############################################################################
#                               CLI ENTRY-POINT                              #
###############################################################################

def main():
    parser = argparse.ArgumentParser(
        description="Run the tool-calling agent on the BlackRock lease-commitment question."
    )
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system-prompt text file.")
    parser.add_argument("--output", required=True, help="File where the agent's final answer will be written.")
    parser.add_argument(
        "--output_verbose", required=True, help="JSON file capturing agent reasoning & tool-call trace."
    )
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat-model name.")
    parser.add_argument("--api_key", default=None, help="OpenAI API key.")
    parser.add_argument("--api_base", default=None, help="Custom OpenAI base URL (if any).")
    args = parser.parse_args()

    # 1️⃣  Load system prompt
    system_prompt = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build and execute agent
    agent = build_agent(args.model_name, args.api_key, args.api_base)
    result = agent.run(system_prompt)

    # 3️⃣  Persist outputs
    Path(args.output).write_text(result.output.strip())

    verbose_payload = {
        "output": result.output,
        "messages": [m.model_dump() if hasattr(m, "model_dump") else str(m) for m in result.messages],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
