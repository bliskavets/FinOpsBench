import argparse
import json
from pathlib import Path
from typing import List, Optional

# ---------------------------------------------------------------------------
# External dependency – smolagents
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _make_tool
except ImportError as exc:  # pragma: no cover
    raise ImportError(
        "The 'smolagents' package is required but not installed. "
        "Install it with `pip install smolagents` before running this script."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific tool functions (imported from our augmented toolset)
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_available_categories,
    list_years_with_receivable_data,
    get_receivable_balance,
    list_years_with_payable_data,
    get_payable_balance,
)

# ===========================================================================
#  smolagents TOOL WRAPPERS                                                   
#  Each callable is decorated with @tool and **must** have a fully-specified  
#  Google-style docstring so that smolagents can generate a JSON schema.      
# ===========================================================================


@_make_tool
def list_available_categories_tool() -> List[str]:
    """Return every money-pool category that exists in the database.

    Returns:
        List[str]: A list containing the names of all categories (e.g.,
        ``["Receivables", "Payables", ...]``).
    """
    return list_available_categories()


@_make_tool
def list_years_with_receivable_data_tool(start_year: int, end_year: int) -> List[int]:
    """List the fiscal years that have *Receivables* data in a range.

    Args:
        start_year (int): The first year of the inclusive interval (e.g., 2013).
        end_year (int):   The last year of the inclusive interval (e.g., 2016).

    Returns:
        List[int]: Sorted list of fiscal years within ``[start_year, end_year]``
        that contain *Receivables* balances in the DB.
    """
    return list_years_with_receivable_data(start_year, end_year)


@_make_tool
def get_receivable_balance_tool(year: int) -> int:
    """Fetch the money-pool *Receivables* balance for a single year.

    Args:
        year (int): Fiscal year whose balance is requested (e.g., 2014).

    Returns:
        int: The balance expressed in **thousands of dollars**.
    """
    return get_receivable_balance(year)


# ------------------  Distraction / non-essential tools ---------------------
@_make_tool
def list_years_with_payable_data_tool(start_year: int, end_year: int) -> List[int]:
    """List fiscal years that have *Payables* data (mostly irrelevant).

    Args:
        start_year (int): First year of the interval.
        end_year (int):   Last year of the interval.

    Returns:
        List[int]: Years containing *Payables* balances.
    """
    return list_years_with_payable_data(start_year, end_year)


@_make_tool
def get_payable_balance_tool(year: int) -> int:
    """Return the *Payables* balance for a given year (irrelevant helper).

    Args:
        year (int): Fiscal year (e.g., 2015).

    Returns:
        int: Payables balance in thousands of dollars.
    """
    return get_payable_balance(year)


# ---------------------------------------------------------------------------
#                AGENT CONSTRUCTION HELPER                                   
# ---------------------------------------------------------------------------

def build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Create and configure a *ToolCallingAgent* wired to the finance tools.

    Args:
        model_name (str): Name/ID of the LLM to use (e.g., ``"gpt-3.5-turbo-0613"``).
        api_key (Optional[str]): OpenAI API key, if not provided via environment.
        api_base (Optional[str]): Custom OpenAI base URL (optional).

    Returns:
        ToolCallingAgent: A ready-to-run agent instance.
    """

    tool_suite = [
        list_available_categories_tool,
        list_years_with_receivable_data_tool,
        get_receivable_balance_tool,
        list_years_with_payable_data_tool,
        get_payable_balance_tool,
    ]

    llm = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tool_suite,
        model=llm,
        max_steps=10,
        verbosity_level=20,      # keep reasoning trace
        return_full_result=True, # needed to save full messages for debugging
    )


# ---------------------------------------------------------------------------
#                            CLI ENTRY-POINT                                 
# ---------------------------------------------------------------------------

def main() -> None:  # noqa: D401
    """Run the LLM-powered agent and store its answer & reasoning trace."""

    parser = argparse.ArgumentParser(description="Execute the financial QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system-prompt text file")
    parser.add_argument("--output", required=True, help="File to write ONLY the agent's final answer")
    parser.add_argument("--output_verbose", required=True, help="JSON file to store the detailed agent trace")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat model to use via OpenAI API")
    parser.add_argument("--api_key", default=None, help="OpenAI API key (if not provided via env var)")
    parser.add_argument("--api_base", default=None, help="Custom OpenAI base URL (optional)")
    args = parser.parse_args()

    # 1️⃣ Read system prompt
    system_prompt = Path(args.system_prompt_file).read_text()

    # 2️⃣ Build and run the agent
    agent = build_agent(args.model_name, args.api_key, args.api_base)
    agent_result = agent.run(system_prompt)
    final_answer: str = agent_result.output.strip()

    # 3️⃣ Persist outputs
    Path(args.output).write_text(final_answer)

    trace_payload = {
        "answer": final_answer,
        "messages": [m.to_dict() if hasattr(m, "to_dict") else str(m) for m in agent_result.messages],
    }
    Path(args.output_verbose).write_text(json.dumps(trace_payload, indent=2))


if __name__ == "__main__":
    main()
