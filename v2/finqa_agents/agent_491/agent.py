import argparse
import json
from pathlib import Path
from typing import List, Optional, Tuple, Any

# ---------------------------------------------------------------------------
# External dependency: smolagents
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent, Tool
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as make_tool
except ImportError as exc:  # pragma: no cover – evaluation env supplies it
    raise ImportError(
        "The 'smolagents' package is required. Install with `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific tool functions (augmented set)
# ---------------------------------------------------------------------------
from tools_augmented import (
    get_nol_amount,
    list_all_nols,
    list_tax_credit_carryforwards,
    get_total_tax_credits,
    sum_tax_credits_by_jurisdiction,
    list_credit_types,
)

###############################################################################
#                     smolagents TOOL WRAPPER DEFINITIONS                     #
###############################################################################


@make_tool
def get_nol_amount_tool(as_of_date: str, jurisdiction: str) -> float:
    """Return the Net-Operating-Loss (NOL) carry-forward amount (millions USD).

    Args:
        as_of_date: Reporting date in ISO format (e.g. "2016-06-30").
        jurisdiction: Jurisdiction name or substring (case-insensitive).

    Returns:
        The NOL amount in millions of USD.
    """

    return get_nol_amount(as_of_date, jurisdiction)


@make_tool
def list_all_nols_tool(as_of_date: str) -> List[Tuple[str, float]]:
    """List every jurisdiction’s NOL amount for the specified date.

    Args:
        as_of_date: Reporting date (ISO-8601).

    Returns:
        List of tuples (jurisdiction, amount_in_millions).
    """

    return list_all_nols(as_of_date)


@make_tool
def list_tax_credit_carryforwards_tool(
    as_of_date: str, jurisdiction: Optional[str] = None
) -> List[Tuple[str, float]]:
    """List tax-credit carry-forwards present on the reporting date.

    Args:
        as_of_date: Reporting date (ISO-8601).
        jurisdiction: Optional jurisdiction filter. If provided, only credits
            belonging to this jurisdiction are returned.

    Returns:
        List of tuples (credit_type, amount_in_millions).
    """

    return list_tax_credit_carryforwards(as_of_date, jurisdiction)


@make_tool
def get_total_tax_credits_tool(as_of_date: str) -> float:
    """Return aggregate amount of ALL tax-credit carry-forwards.

    Args:
        as_of_date: Reporting date (ISO-8601).

    Returns:
        Total tax-credit balance in millions USD.
    """

    return get_total_tax_credits(as_of_date)


@make_tool
def sum_tax_credits_by_jurisdiction_tool(as_of_date: str, jurisdiction: str) -> float:
    """Return total tax-credit balance for one jurisdiction.

    Args:
        as_of_date: Reporting date (ISO-8601).
        jurisdiction: Jurisdiction name or substring.

    Returns:
        Aggregate credit amount in millions USD.
    """

    return sum_tax_credits_by_jurisdiction(as_of_date, jurisdiction)


@make_tool
def list_credit_types_tool(as_of_date: str) -> List[str]:
    """Return distinct credit-type names with balances on the date.

    Args:
        as_of_date: Reporting date (ISO-8601).

    Returns:
        List of credit-type names.
    """

    return list_credit_types(as_of_date)


###############################################################################
#                            AGENT CONSTRUCTION                               #
###############################################################################

def _build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Create and return a smolagents ToolCallingAgent instance."""

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    tool_objects: List[Tool] = [
        get_nol_amount_tool,
        list_all_nols_tool,
        list_tax_credit_carryforwards_tool,
        get_total_tax_credits_tool,
        sum_tax_credits_by_jurisdiction_tool,
        list_credit_types_tool,
    ]

    return ToolCallingAgent(
        tools=tool_objects,
        model=model,
        max_steps=12,
        verbosity_level=20,  # include reasoning details
        return_full_result=True,
    )


###############################################################################
#                           SERIALISATION HELPERS                             #
###############################################################################

def _serialise_messages(msgs: List[Any]) -> List[Any]:
    """Convert ChatMessage / pydantic objects to plain JSON-serialisable forms."""
    serialised = []
    for m in msgs:
        # Common attribute in OpenAI/ChatMessage types
        if hasattr(m, "dict"):
            serialised.append(m.dict())
        elif hasattr(m, "model_dump"):
            # pydantic v2
            serialised.append(m.model_dump())
        else:
            serialised.append(str(m))
    return serialised


###############################################################################
#                               CLI ENTRY-POINT                               #
###############################################################################

def main() -> None:  # noqa: D401 – imperative
    """Run the LLM agent with the supplied system prompt."""

    parser = argparse.ArgumentParser(description="Execute the tool-calling LLM agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt file")
    parser.add_argument("--output", required=True, help="File to write the agent's final answer")
    parser.add_argument("--output_verbose", required=True, help="JSON file with reasoning & tool calls")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Model name for OpenAI chat endpoint")
    parser.add_argument("--api_key", default=None, help="OpenAI API key")
    parser.add_argument("--api_base", default=None, help="OpenAI API base URL (optional)")
    args = parser.parse_args()

    # 1️⃣  System prompt
    system_prompt = Path(args.system_prompt_file).read_text(encoding="utf-8")

    # 2️⃣  Build & run agent
    agent = _build_agent(args.model_name, args.api_key, args.api_base)
    agent_result = agent.run(system_prompt)
    final_answer: str = agent_result.output.strip()

    # 3️⃣  Serialise verbose payload safely
    verbose_payload = {
        "output": final_answer,
        "messages": _serialise_messages(agent_result.messages),
    }

    # 4️⃣  Persist outputs
    Path(args.output).write_text(final_answer, encoding="utf-8")
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2), encoding="utf-8")


if __name__ == "__main__":  # pragma: no cover
    main()