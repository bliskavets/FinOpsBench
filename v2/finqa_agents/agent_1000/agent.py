import argparse
import json
from pathlib import Path
from typing import List, Optional

# ---------------------------------------------------------------------------
# External dependency – smolagents library.
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent, Tool
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _smol_tool
except ImportError as exc:  # pragma: no cover – the evaluation environment must have it
    raise ImportError(
        "The 'smolagents' package is required for agent.py to run. "
        "Install it with `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific low-level functions imported from our augmented toolset.
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_available_fiscal_years,
    get_year_ids_in_range,
    get_category_id_by_name,
    get_deduction_amount,
    get_addition_amount_for_year,
    get_total_deduction_amount_for_category,
)

################################################################################
# 🛠  Wrap each domain function with the @tool decorator expected by smolagents
################################################################################

@_smol_tool
def list_available_fiscal_years_tool() -> List[int]:
    """Return every fiscal year present in the synthetic database.  

    Returns:
        List[int]: A list of fiscal years in ascending order.
    """
    return list_available_fiscal_years()


@_smol_tool
def get_year_ids_in_range_tool(start_year: int, end_year: int) -> List[int]:
    """Translate a span of fiscal years into internal row-IDs.

    Args:
        start_year (int): The *first* fiscal year in the desired range (inclusive).
        end_year (int): The *last* fiscal year in the desired range (inclusive).

    Returns:
        List[int]: Primary-key IDs from the ``fiscal_years`` table that fall
            inside the requested range, ordered chronologically.  Years that do
            not exist in the database are silently skipped.
    """
    return get_year_ids_in_range(start_year, end_year)


@_smol_tool
def get_category_id_by_name_tool(category_name: str) -> int:
    """Resolve a textual deduction category to its internal ID.

    Args:
        category_name (str): Exact name of the deduction category as stored in
            the database (e.g. "disposition and retirements").

    Returns:
        int: The primary-key ID of the requested category.
    """
    return get_category_id_by_name(category_name)


@_smol_tool
def get_deduction_amount_tool(year_id: int, category_id: int) -> Optional[float]:
    """Retrieve the deduction amount for a (year, category) tuple.

    Args:
        year_id (int): Primary-key from the ``fiscal_years`` table.
        category_id (int): Primary-key from the ``deduction_categories`` table.

    Returns:
        float | None: The deduction amount (absolute value) if present; ``None``
        otherwise.
    """
    return get_deduction_amount(year_id, category_id)


# ---------------------------------------------------------------------------
# Supplemental / distractor tools – not needed for the optimal plan, but kept
# to increase task complexity.
# ---------------------------------------------------------------------------

@_smol_tool
def get_addition_amount_for_year_tool(year: int) -> Optional[float]:
    """Return the *addition* (not deduction) amount for a given fiscal year.

    Args:
        year (int): Fiscal year (e.g. 2005).

    Returns:
        float | None: Addition amount for the year, or ``None`` if absent.
    """
    return get_addition_amount_for_year(year)


@_smol_tool
def get_total_deduction_amount_for_category_tool(category_name: str) -> float:
    """Return the total deductions across *all* years for a category.

    Args:
        category_name (str): Deduction category name.

    Returns:
        float: Sum of deduction amounts for the category (0.0 if none).
    """
    return get_total_deduction_amount_for_category(category_name)


# ---------------------------------------------------------------------------
# Helper to construct the agent.
# ---------------------------------------------------------------------------

def build_agent(
    model_name: str = "gpt-3.5-turbo-0613",
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> ToolCallingAgent:
    """Instantiate and return a ToolCallingAgent wired to our tools.

    Args:
        model_name (str): The chat model to use.
        api_key (str, optional): API key for the model provider.
        api_base (str, optional): Alternative base URL for the API.

    Returns:
        ToolCallingAgent: Configured agent ready to run.
    """

    tool_objs: List[Tool] = [
        list_available_fiscal_years_tool,
        get_year_ids_in_range_tool,
        get_category_id_by_name_tool,
        get_deduction_amount_tool,
        get_addition_amount_for_year_tool,
        get_total_deduction_amount_for_category_tool,
    ]

    chat_model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    agent = ToolCallingAgent(
        tools=tool_objs,
        model=chat_model,
        max_steps=10,
        verbosity_level=0,
        return_full_result=True,
    )
    return agent


# ---------------------------------------------------------------------------
# 🏁  CLI entry-point invoked by the evaluation harness.
# ---------------------------------------------------------------------------

def main():  # noqa: D401 – simple main function
    """Run the LLM agent with the provided system prompt and persist outputs."""

    parser = argparse.ArgumentParser(description="Run the financial QA agent that utilises smolagents tool calls.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Underlying chat-model name")
    parser.add_argument("--api_key", default=None, help="OpenAI API key (or compatible)")
    parser.add_argument("--api_base", default=None, help="OpenAI API base URL (optional)")
    parser.add_argument("--output", required=True, help="Path to a file where the agent's final answer will be written")
    parser.add_argument("--output_verbose", required=True, help="JSON file capturing the agent's full reasoning & tool call history")
    args = parser.parse_args()

    # 1️⃣  Read the system prompt
    system_prompt = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build and run the agent
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    agent_result = agent.run(system_prompt)

    final_answer: str = agent_result.output.strip()

    # Prepare verbose dump – ensure JSON serialisable
    verbose_content = {
        "output": agent_result.output,
        "messages": [m.model_dump() if hasattr(m, "model_dump") else str(m) for m in agent_result.messages],
    }

    # 3️⃣  Persist outputs
    Path(args.output).write_text(final_answer)
    Path(args.output_verbose).write_text(json.dumps(verbose_content, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
