import argparse
import json
from pathlib import Path
from typing import List, Optional

# ---------------------------------------------------------------------------
# 3rd-party dependency – the *smolagents* package must be available in the
# evaluation environment.  We fail loudly if it is missing so the error is
# obvious during CI.
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent, Tool
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _make_tool
except ImportError as exc:  # pragma: no cover
    raise ImportError(
        "The 'smolagents' package is required for agent execution. Install it "
        "via `pip install smolagents` before running this script."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific helper functions (imported from our augmented tool layer)
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_all_expense_categories,
    find_category_ids_by_keyword,
    get_expense_amount,
    sum_amounts,
    calculate_percentage_change,
    get_random_other_category_ids,
)

###############################################################################
# Tool wrappers – we decorate the raw helper functions so that **smolagents**
# can discover their signatures and build the JSON schemas required for tool
# calling.  Each docstring follows *Google* style so that the automatic schema
# generator can parse argument descriptions without error.
###############################################################################


@_make_tool
def list_all_expense_categories_tool() -> List[str]:
    """Return the full list of SG&A expense category names that exist.

    Returns:
        List[str]: Every category name, sorted alphabetically.
    """
    return list_all_expense_categories()


@_make_tool
def find_category_ids_by_keyword_tool(keyword: str) -> List[int]:
    """Find expense-category IDs whose *name* contains the given keyword.

    Args:
        keyword (str): Case-insensitive substring to search for
            (e.g., "rent expense").

    Returns:
        List[int]: IDs of matching categories ordered by ID.
    """
    return find_category_ids_by_keyword(keyword)


@_make_tool
def get_expense_amount_tool(year: int, category_id: int) -> float:
    """Retrieve the SG&A amount (in millions USD) for a year & category.

    Args:
        year (int): Fiscal year of interest, e.g. **2014**.
        category_id (int): Primary-key ID of the expense category.

    Returns:
        float: Expense amount expressed in millions of U.S. dollars.
    """
    return get_expense_amount(year, category_id)


@_make_tool
def sum_amounts_tool(amounts: List[float]) -> float:
    """Sum together a list of monetary amounts.

    Args:
        amounts (List[float]): Individual amounts (millions USD).

    Returns:
        float: The total of *amounts* (millions USD).
    """
    return sum_amounts(amounts)


@_make_tool
def calculate_percentage_change_tool(previous_amount: float, new_amount: float) -> float:
    """Compute the percentage change from *previous_amount* to *new_amount*.

    Args:
        previous_amount (float): Baseline amount – denominator (millions USD).
        new_amount (float): Follow-on amount – numerator component (millions USD).

    Returns:
        float: Percent change (unrounded, e.g., 41.0169 …).
    """
    return calculate_percentage_change(previous_amount, new_amount)


@_make_tool
def get_random_other_category_ids_tool(sample_size: int = 2) -> List[int]:
    """Return a random sample of non-rent SG&A category IDs **(decoy)**.

    Args:
        sample_size (int, optional): How many IDs to return. Defaults to 2.

    Returns:
        List[int]: Random selection of category IDs unrelated to rent.
    """
    return get_random_other_category_ids(sample_size)


###############################################################################
# Helper – build the ToolCallingAgent                                        #
###############################################################################

def build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Assemble and return a *smolagents* ToolCallingAgent wired to our tools.

    Args:
        model_name (str): Name of the chat model (e.g., "gpt-3.5-turbo-0613").
        api_key (Optional[str]): OpenAI API key.
        api_base (Optional[str]): Custom API base URL if required.

    Returns:
        ToolCallingAgent: Configured agent ready for inference.
    """

    tools: List[Tool] = [
        list_all_expense_categories_tool,
        find_category_ids_by_keyword_tool,
        get_expense_amount_tool,
        sum_amounts_tool,
        calculate_percentage_change_tool,
        get_random_other_category_ids_tool,  # decoy
    ]

    llm = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    agent = ToolCallingAgent(
        tools=tools,
        model=llm,
        max_steps=12,
        verbosity_level=20,  # higher value → keep full reasoning for debug
        return_full_result=True,
    )
    return agent


###############################################################################
# CLI entry point                                                            #
###############################################################################

def main() -> None:
    parser = argparse.ArgumentParser(description="Run the financial QA agent (smolagents-based)")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file")
    parser.add_argument("--output", required=True, help="File where the agent's final answer will be written")
    parser.add_argument("--output_verbose", required=True, help="JSON file with reasoning & tool-call history")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="OpenAI chat-model to use")
    parser.add_argument("--api_key", default=None, help="OpenAI API key (env var fallback applies)")
    parser.add_argument("--api_base", default=None, help="Optional custom OpenAI base URL")
    args = parser.parse_args()

    # 1️⃣  Read system prompt
    system_prompt = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build and execute agent
    agent = build_agent(args.model_name, args.api_key, args.api_base)
    agent_result = agent.run(system_prompt)
    final_answer: str = agent_result.output.strip()

    # 3️⃣  Persist outputs
    Path(args.output).write_text(final_answer)

    verbose_payload = {
        "final_answer": final_answer,
        "messages": [
            m.model_dump() if hasattr(m, "model_dump") else str(m) for m in agent_result.messages
        ],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()