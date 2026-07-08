import argparse
import json
from pathlib import Path
from typing import List, Dict, Any, Optional

# ---------------------------------------------------------------------------
# External dependency – smolagents
# ---------------------------------------------------------------------------
try:
    from smolagents.tools import tool as _make_tool
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
except ImportError as exc:  # pragma: no cover – smolagents is expected in eval env
    raise ImportError(
        "The 'smolagents' package is required. Install it with `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific helpers imported from the *augmented* toolset
# ---------------------------------------------------------------------------
from tools_augmented import (
    lookup_company_id,
    list_buyback_programs,
    get_yearly_shares_repurchased,
    get_monthly_shares_for_program,
    get_authorised_shares,
    list_q4_months,
)

###############################################################################
#          Thin wrappers turning Python functions into smolagents Tools       #
###############################################################################

@_make_tool
def lookup_company_id_tool(company_name: str) -> int:
    """Return the numeric id used in the database for *company_name*.

    Args:
        company_name: The exact or case-insensitive company name, e.g. "UPC Corp".

    Returns:
        The integer primary-key id corresponding to the supplied company name.
    """
    return lookup_company_id(company_name)


@_make_tool
def list_buyback_programs_tool(company_id: int) -> List[Dict[str, Any]]:
    """List all share-repurchase programmes defined for a company.

    Args:
        company_id: Internal numeric id obtained via ``lookup_company_id_tool``.

    Returns:
        A list of dictionaries.  Each dict has keys ``program_id``,
        ``program_name``, ``start_date``, ``end_date`` and ``authorised_shares``.
    """
    return list_buyback_programs(company_id)


@_make_tool
def get_yearly_shares_repurchased_tool(company_id: int, year: int) -> int:
    """Return the total number of shares the company repurchased in *year*.

    Args:
        company_id: Internal numeric id identifying the company.
        year: Four-digit fiscal year (e.g. 2018).

    Returns:
        Total shares repurchased in the given calendar year.
    """
    return get_yearly_shares_repurchased(company_id, year)


@_make_tool
def get_monthly_shares_for_program_tool(
    program_id: int, year: int, month_abbrev: str
) -> int:
    """Aggregate shares repurchased in a specific month of a repurchase programme.

    Args:
        program_id: Numeric id of the buy-back programme.
        year: Calendar year (e.g. 2018).
        month_abbrev: Three-letter English month abbreviation with initial
            capital letter (e.g. "Oct").

    Returns:
        The total number of shares repurchased in the specified month.
    """
    return get_monthly_shares_for_program(program_id, year, month_abbrev)


@_make_tool
def get_authorised_shares_tool(program_id: int) -> int:
    """Return the maximum number of shares authorised under a programme.

    Args:
        program_id: Numeric id of the buy-back programme.

    Returns:
        The total number of shares the board authorised for repurchase.
    """
    return get_authorised_shares(program_id)


@_make_tool
def list_q4_months_tool() -> List[str]:
    """Return the canonical list of months that constitute the fourth quarter.

    Returns:
        A list ``["Oct", "Nov", "Dec"]``.
    """
    return list_q4_months()

###############################################################################
#                               Agent builder                                #
###############################################################################

def build_agent(
    model_name: str = "gpt-3.5-turbo-0613",
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> ToolCallingAgent:
    """Create a *smolagents* ToolCallingAgent wired to our finance tools.

    Args:
        model_name: Identifier of the chat model to be used (defaults to
            ``gpt-3.5-turbo-0613``).
        api_key: API key for the OpenAI compatible endpoint.  If ``None`` the
            environment variable expected by the model backend is used.
        api_base: Optional custom base URL for an OpenAI-compatible endpoint.

    Returns:
        An initialised ``ToolCallingAgent`` instance ready for ``run``.
    """
    tool_objs = [
        lookup_company_id_tool,
        list_buyback_programs_tool,
        get_yearly_shares_repurchased_tool,
        get_monthly_shares_for_program_tool,
        get_authorised_shares_tool,  # included as a harmless distractor
        list_q4_months_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    agent = ToolCallingAgent(
        tools=tool_objs,
        model=model,
        max_steps=10,
        verbosity_level=20,  # keeps full reasoning in the result object
        return_full_result=True,
    )
    return agent

###############################################################################
#                                   CLI                                       #
###############################################################################

def _serialise_messages(msgs):
    """Convert ChatMessage objects coming from smolagents into JSON-able dicts."""
    out = []
    for m in msgs:
        # ChatMessage inherits from pydantic BaseModel in smolagents ≥0.5
        if hasattr(m, "model_dump"):
            out.append(m.model_dump())
        else:
            out.append(str(m))
    return out


def main() -> None:
    """Run the LLM agent with the provided system prompt and save outputs."""

    parser = argparse.ArgumentParser(description="Run the share-repurchase QA agent")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file")
    parser.add_argument("--output", required=True, help="File to write the agent's final answer")
    parser.add_argument(
        "--output_verbose",
        required=True,
        help="JSON file to write the agent's reasoning & tool-call history",
    )
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="OpenAI chat-model name")
    parser.add_argument("--api_key", default=None, help="OpenAI API key (optional, overrides env var)")
    parser.add_argument("--api_base", default=None, help="OpenAI compatible base URL (optional)")
    args = parser.parse_args()

    # 1️⃣  Read system prompt
    system_prompt: str = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build & run agent
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    agent_result = agent.run(system_prompt)

    # ``ToolCallingAgent.run`` returns a ``RunResult``; expose ``output`` attr
    final_answer: str = agent_result.output if hasattr(agent_result, "output") else str(agent_result)

    # 3️⃣  Persist outputs
    Path(args.output).write_text(final_answer.strip())

    verbose_payload = {
        "output": final_answer,
        "messages": _serialise_messages(agent_result.messages) if hasattr(agent_result, "messages") else None,
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
