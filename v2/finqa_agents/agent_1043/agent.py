import argparse
import json
from pathlib import Path
from typing import List, Optional

# ---------------------------------------------------------------------------
# 3rd-party dependency: smolagents
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as make_tool
except ImportError as exc:  # pragma: no cover
    raise ImportError(
        "The 'smolagents' package is required to run the agent. Install it with\n"
        "    pip install smolagents\n"
        "before executing this script."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific tool functions from the augmented environment
# ---------------------------------------------------------------------------
from tools_augmented import (
    get_company_id,
    get_account_id,
    get_statement_id,
    get_account_balance_by_statement,
    compute_absolute_change,
    convert_change_to_percentage,
    list_accounts_for_company,
    get_average_goodwill,
)

###############################################################################
# Tool wrappers (required because smolagents needs rich docstrings to build   #
# JSON schemas).  Each wrapper is a very thin pass-through to the underlying   #
# implementation that lives in tools_augmented.py.                            #
###############################################################################

@make_tool
def get_company_id_tool(company_name: str) -> int:  # noqa: D401
    """Return the unique identifier of a company.

    Args:
        company_name: The exact (case-insensitive) company name.

    Returns:
        Integer primary key for *company_name* in the database.
    """
    return get_company_id(company_name)


@make_tool
def get_account_id_tool(account_name: str) -> int:  # noqa: D401
    """Return the unique identifier of an account.

    Args:
        account_name: Human-readable account name (e.g., "Goodwill").

    Returns:
        Integer primary key for *account_name* in the database.
    """
    return get_account_id(account_name)


@make_tool
def get_statement_id_tool(company_id: int, fiscal_year: int) -> int:  # noqa: D401
    """Return the statement_id for a (company, year) pair.

    Args:
        company_id: Numeric identifier returned by get_company_id.
        fiscal_year: Fiscal year (e.g., 2017).

    Returns:
        statement_id corresponding to the requested record.
    """
    return get_statement_id(company_id, fiscal_year)


@make_tool
def get_account_balance_by_statement_tool(statement_id: int, account_id: int) -> float:  # noqa: D401
    """Return the monetary balance (in thousands USD) for an account.

    Args:
        statement_id: Financial-statement identifier.
        account_id: Account identifier (e.g., ID for "Goodwill").

    Returns:
        Recorded amount in thousands of U.S. dollars.
    """
    return get_account_balance_by_statement(statement_id, account_id)


@make_tool
def compute_absolute_change_tool(old_value: float, new_value: float) -> float:  # noqa: D401
    """Compute new_value − old_value.

    Args:
        old_value: Baseline numeric value.
        new_value: Updated numeric value.

    Returns:
        Difference (*positive* indicates an increase).
    """
    return compute_absolute_change(old_value, new_value)


@make_tool
def convert_change_to_percentage_tool(original_value: float, change: float) -> float:  # noqa: D401
    """Convert an absolute change into a percentage of the original value.

    Args:
        original_value: Denominator value.
        change: Absolute change (numerator).

    Returns:
        Percentage representation (e.g., 16.3 for 16.3%).
    """
    return convert_change_to_percentage(original_value, change)


@make_tool
def list_accounts_for_company_tool(company_name: str) -> List[str]:  # noqa: D401
    """List all distinct account names that appear for *company_name*.

    Args:
        company_name: Full company name (case-insensitive).

    Returns:
        List of account names.
    """
    return list_accounts_for_company(company_name)


@make_tool
def get_average_goodwill_tool(company_name: str) -> float:  # noqa: D401
    """Return the average goodwill across all years for a company.

    Args:
        company_name: Full company name (case-insensitive).

    Returns:
        Average goodwill (thousands USD).
    """
    return get_average_goodwill(company_name)

###############################################################################
# Helper – construct the agent with all tool wrappers wired in                #
###############################################################################

def build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Create and return a smolagents ToolCallingAgent instance."""

    tool_registry = [
        get_company_id_tool,
        get_account_id_tool,
        get_statement_id_tool,
        get_account_balance_by_statement_tool,
        compute_absolute_change_tool,
        convert_change_to_percentage_tool,
        list_accounts_for_company_tool,
        get_average_goodwill_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    # return_full_result=True → we get both final answer & message trace
    return ToolCallingAgent(
        tools=tool_registry,
        model=model,
        max_steps=12,
        return_full_result=True,
    )


###############################################################################
# CLI entry-point                                                             #
###############################################################################

def _serialize_messages(messages):
    """Convert ChatMessage objects into JSON-serialisable dicts."""
    serialised = []
    for m in messages:
        # Fall back to str(m) if we cannot introspect fields safely.
        try:
            serialised.append({
                "role": getattr(m, "role", None),
                "content": getattr(m, "content", str(m)),
                "name": getattr(m, "name", None),
            })
        except Exception:  # pragma: no cover
            serialised.append(str(m))
    return serialised


def main() -> None:  # noqa: D401
    """Run the agent with the provided system prompt and save outputs."""

    parser = argparse.ArgumentParser(description="Run the tool-calling financial QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system-prompt text file.")
    parser.add_argument("--output", required=True, help="File where the agent's final answer will be written.")
    parser.add_argument(
        "--output_verbose",
        required=True,
        help="JSON file with the agent's reasoning/tool-call trace.",
    )
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="OpenAI model name.")
    parser.add_argument("--api_key", default=None, help="OpenAI API key.")
    parser.add_argument("--api_base", default=None, help="OpenAI API base URL (optional).")
    args = parser.parse_args()

    # 1️⃣  Load the system prompt
    system_prompt = Path(args.system_prompt_file).read_text(encoding="utf-8")

    # 2️⃣  Build and run the agent
    agent = build_agent(args.model_name, args.api_key, args.api_base)
    result = agent.run(system_prompt)

    final_answer = result.output.strip()

    # 3️⃣  Persist outputs
    Path(args.output).write_text(final_answer, encoding="utf-8")

    verbose_payload = {
        "answer": final_answer,
        "messages": _serialize_messages(result.messages),
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
