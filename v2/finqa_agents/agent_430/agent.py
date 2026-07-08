import argparse
import json
from pathlib import Path
from typing import List, Optional

# ---------------------------------------------------------------------------
# Third-party dependency (present inside the evaluation container)
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as make_tool
except ImportError as exc:  # pragma: no cover – the checker will have smolagents
    raise ImportError(
        "The 'smolagents' package is required but could not be imported. "
        "Install it with `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific helper functions coming from our augmented tool-set
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_statement_types,
    get_statement_id,
    list_item_codes,
    get_item_value,
    compute_net_income,
    get_net_income_direct,
    get_segment_operating_income,
)

###############################################################################
#                              ──  WRAPPERS  ──                              #
# Each Python function is wrapped with the @make_tool decorator so that the   #
# LLM can invoke it through the ToolCallingAgent interface.  **All**         #
# parameters appearing in the function signature MUST be documented in the   #
# docstring; otherwise smolagents will refuse to auto-generate the JSON       #
# schema (this caused the previous crash).                                    #
###############################################################################


@make_tool
def list_statement_types_tool(year: int) -> List[str]:
    """List all financial-statement types that exist for *year*.

    Args:
        year: Fiscal year for which to list statement types (e.g., ``2016``).

    Returns:
        A list of statement-type strings, such as ``["GAAP", "NonGAAP"]``.
    """

    return list_statement_types(year)


@make_tool
def get_statement_id_tool(year: int, statement_type: str) -> int:
    """Fetch the internal ``statement_id`` for a given (year, statement_type).

    Args:
        year: Fiscal year of interest.
        statement_type: Statement type description (case-insensitive), e.g.,
            ``"GAAP"`` or ``"NonGAAP"``.

    Returns:
        The numeric *statement_id* corresponding to the requested pair.  If it
        does not exist this function raises ``ValueError`` so the agent can
        react accordingly.
    """

    stmt_id = get_statement_id(year, statement_type)
    if stmt_id is None:
        raise ValueError("Statement not found for given year / type.")
    return stmt_id


@make_tool
def list_item_codes_tool(statement_id: int) -> List[str]:
    """Return all line-item codes contained inside a financial statement.

    Args:
        statement_id: Primary-key identifier of the statement whose items you
            wish to inspect.

    Returns:
        A list of item codes such as ``["OPER_INC", "TAX_EXP", "NET_INC"]``.
    """

    return list_item_codes(statement_id)


@make_tool
def get_item_value_tool(statement_id: int, item_code: str) -> float:
    """Retrieve the numeric *value* (in millions) for a specific line-item.

    Args:
        statement_id: Identifier of the financial statement.
        item_code: Code of the desired line-item (e.g., ``"OPER_INC"``).

    Returns:
        The monetary amount expressed in *millions* of USD.
    """

    return get_item_value(statement_id, item_code)


@make_tool
def compute_net_income_tool(operating_income: float, income_tax_expense: float) -> int:
    """Helper to compute Net Income.

    Args:
        operating_income: Operating Income (in millions).
        income_tax_expense: Income Tax Expense (in millions).

    Returns:
        ``int`` – *Operating Income − Income Tax Expense*, rounded to the
        nearest million.
    """

    return compute_net_income(operating_income, income_tax_expense)


###############################################################################
#                    Optional / distracting tool wrappers                     #
###############################################################################


@make_tool
def get_net_income_direct_tool(statement_id: int) -> float:
    """Return Net Income directly if the statement contains it.

    Args:
        statement_id: Identifier of the statement.

    Returns:
        The Net Income figure (in millions) if present; otherwise the function
        raises ``ValueError`` so that the agent can choose an alternative path.
    """

    direct_val = get_net_income_direct(statement_id)
    if direct_val is None:
        raise ValueError("Net Income not present for this statement.")
    return direct_val


@make_tool
def get_segment_operating_income_tool(year: int, segment_name: str) -> float:
    """Operating income for an individual business segment (decoy helper).

    Args:
        year: Fiscal year.
        segment_name: Name of the segment (case-insensitive).

    Returns:
        Operating income for the specific segment.  Raises ``ValueError`` if the
        pair is not found.  Note: This information is *not* required to answer
        the target question – it exists solely to increase search space.
    """

    seg_value = get_segment_operating_income(year, segment_name)
    if seg_value is None:
        raise ValueError("Segment / year combination not found.")
    return seg_value


# ---------------------------------------------------------------------------
#                 Build a ToolCallingAgent instance for CLI use              
# ---------------------------------------------------------------------------

def build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Assemble and return the tool-calling agent.

    Args:
        model_name: The chat-model name understood by ``OpenAIModel``.
        api_key:    OpenAI API key (can be ``None`` if the runtime supplies it
                     via environment variable).
        api_base:   Override for the OpenAI API base URL (optional).

    Returns:
        A ``ToolCallingAgent`` wired to our domain-specific tools.
    """

    tools = [
        list_statement_types_tool,
        get_statement_id_tool,
        list_item_codes_tool,
        get_item_value_tool,
        compute_net_income_tool,
        get_net_income_direct_tool,
        get_segment_operating_income_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tools,
        model=model,
        max_steps=12,
        verbosity_level=20,
        return_full_result=True,
    )


# ---------------------------------------------------------------------------
#                              CLI entry-point                               
# ---------------------------------------------------------------------------

def main() -> None:
    """Run the LLM-based agent and persist the outputs to the file system."""

    parser = argparse.ArgumentParser(description="Execute the synthetic-finance QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system-prompt text file")
    parser.add_argument("--output", required=True, help="File where the agent's final answer will be saved")
    parser.add_argument(
        "--output_verbose",
        required=True,
        help="JSON file that will store the agent's messages & final answer",
    )
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="OpenAI chat-model name")
    parser.add_argument("--api_key", default=None, help="OpenAI API key")
    parser.add_argument("--api_base", default=None, help="OpenAI API base URL")
    args = parser.parse_args()

    # 1️⃣  Read the system prompt
    system_prompt = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build and run the agent
    agent = build_agent(args.model_name, args.api_key, args.api_base)
    run_result = agent.run(system_prompt)
    final_answer: str = run_result.output.strip()

    # 3️⃣  Persist the plain answer
    Path(args.output).write_text(final_answer)

    # 4️⃣  Persist a verbose payload including the message history
    verbose_payload = {
        "final_answer": final_answer,
        "messages": run_result.messages,  # already JSON-serialisable
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2, default=str))


if __name__ == "__main__":
    main()