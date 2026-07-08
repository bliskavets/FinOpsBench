import argparse
import json
from pathlib import Path
from typing import List, Optional

# ---------------------------------------------------------------------------
# 3rd-party dependency: smolagents (must be present in the evaluation env)
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent  # type: ignore
    from smolagents.models import OpenAIModel  # type: ignore
    from smolagents.tools import tool as make_tool  # type: ignore
except ImportError as exc:  # pragma: no cover – evaluation env is expected to have it
    raise ImportError(
        "The 'smolagents' package is required to run the agent. Install with `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific Python helpers imported from our augmented toolset
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_all_companies,
    get_company_id_by_name,
    list_income_statement_years,
    get_statement_id,
    get_line_item_amount,
    calculate_difference,
    get_operating_income,       # distraction (not needed for correct solution)
    list_statement_line_items,  # distraction (not needed for correct solution)
)

###############################################################################
#                               Tool wrappers                                #
###############################################################################
# NOTE: smolagents inspects each wrapper's *type hints* and *docstring* to
#       auto-generate a JSON schema for function-calling.  The docstring must
#       describe **every** parameter under an "Args:" section, otherwise the
#       library raises a DocstringParsingException.  We therefore adopt the
#       Google-style docstring convention throughout.
###############################################################################

@make_tool
def list_all_companies_tool() -> List[str]:
    """Return an alphabetically sorted list of every company name stored in the
    finance database.

    Returns:
        List[str]: The list of company names (sorted A→Z).
    """

    return list_all_companies()


@make_tool
def get_company_id_by_name_tool(name: str) -> Optional[int]:
    """Resolve the internal numeric identifier that corresponds to a company.

    Args:
        name (str): The exact company name (case-sensitive) as stored in the
            *companies* table.

    Returns:
        Optional[int]: The company ID, or ``None`` if the company does not
            exist in the database.
    """

    return get_company_id_by_name(name)


@make_tool
def list_income_statement_years_tool(company_id: int) -> List[int]:
    """List fiscal years for which an Income Statement exists for a company.

    Args:
        company_id (int): Internal company identifier obtained from
            ``get_company_id_by_name_tool``.

    Returns:
        List[int]: Sorted list of fiscal years (e.g. ``[2008, 2009, 2010]``).
    """

    return list_income_statement_years(company_id)


@make_tool
def get_statement_id_tool(company_id: int, year: int, statement_type: str = "Income Statement") -> Optional[int]:
    """Fetch the unique ID of a specific financial statement.

    Args:
        company_id (int): Internal company identifier.
        year (int): Fiscal year of interest (e.g. 2010).
        statement_type (str, optional): The category of statement to look up.
            Defaults to "Income Statement".

    Returns:
        Optional[int]: The statement ID or ``None`` if the record does not
            exist.
    """

    return get_statement_id(company_id, year, statement_type)


@make_tool
def get_line_item_amount_tool(statement_id: int, line_item_name: str) -> Optional[int]:
    """Return the numeric amount (in **millions** of USD) for a line item.

    Args:
        statement_id (int): Identifier of the statement obtained from
            ``get_statement_id_tool``.
        line_item_name (str): Exact line-item label (e.g. "Net revenue").

    Returns:
        Optional[int]: Dollar amount in millions, or ``None`` if the line item
            is absent.
    """

    return get_line_item_amount(statement_id, line_item_name)


@make_tool
def calculate_difference_tool(newer_amount: int, older_amount: int) -> int:
    """Compute *newer_amount − older_amount*.

    Args:
        newer_amount (int): The more recent value.
        older_amount (int): The earlier value to subtract.

    Returns:
        int: Arithmetic difference of the two inputs.
    """

    return calculate_difference(newer_amount, older_amount)

###############################################################################
#           Additional / distraction tools (wired but non-essential)          #
###############################################################################

@make_tool
def get_operating_income_tool(statement_id: int) -> Optional[int]:
    """Return the *Operating income* amount for the specified statement.

    Args:
        statement_id (int): Identifier of the financial statement.

    Returns:
        Optional[int]: Operating income (millions) or ``None`` if missing.
    """

    return get_operating_income(statement_id)


@make_tool
def list_statement_line_items_tool(statement_id: int) -> List[str]:
    """List every line-item name available for a given statement.

    Args:
        statement_id (int): Identifier of the financial statement.

    Returns:
        List[str]: Alphabetically sorted list of line-item labels.
    """

    return list_statement_line_items(statement_id)

###############################################################################
#                               Agent builder                                #
###############################################################################

def build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Construct and return a *ToolCallingAgent* wired to our finance tools.

    Args:
        model_name (str): The chat-model identifier understood by OpenAI.
        api_key (Optional[str]): OpenAI API key (may rely on environment vars).
        api_base (Optional[str]): Custom base URL for OpenAI-compatible APIs.

    Returns:
        ToolCallingAgent: Configured agent instance ready for inference.
    """

    tool_objects = [
        list_all_companies_tool,
        get_company_id_by_name_tool,
        list_income_statement_years_tool,
        get_statement_id_tool,
        get_line_item_amount_tool,
        calculate_difference_tool,
        # distractions
        get_operating_income_tool,
        list_statement_line_items_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tool_objects,
        model=model,
        max_steps=10,        # plenty for multi-hop reasoning
        verbosity_level=20,  # record rich trace for debugging
        return_full_result=True,
    )

###############################################################################
#                                    CLI                                     #
###############################################################################

def main() -> None:
    """Entry-point executed by the evaluation harness."""

    parser = argparse.ArgumentParser(description="Run the financial QA agent with tool usage.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system-prompt text file")
    parser.add_argument("--output", required=True, help="File where the agent's final answer will be written")
    parser.add_argument("--output_verbose", required=True, help="JSON file capturing agent trace & answer")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat model name for OpenAIModel")
    parser.add_argument("--api_key", default=None, help="OpenAI API key (falls back to env vars if omitted)")
    parser.add_argument("--api_base", default=None, help="Optional custom OpenAI-compatible base URL")
    args = parser.parse_args()

    # 1️⃣  Load system prompt
    system_prompt = Path(args.system_prompt_file).read_text(encoding="utf-8")

    # 2️⃣  Build and execute the agent
    agent = build_agent(args.model_name, args.api_key, args.api_base)
    result = agent.run(system_prompt)

    final_answer: str = result.output.strip()

    # 3️⃣  Persist outputs
    Path(args.output).write_text(final_answer, encoding="utf-8")

    verbose_payload = {
        "final_answer": final_answer,
        "messages": [m.__dict__ if hasattr(m, "__dict__") else str(m) for m in result.messages],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()