import argparse
import json
from pathlib import Path
from typing import List, Tuple, Optional, Dict, Any

# ---------------------------------------------------------------------------
# Third-party dependency: smolagents
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _make_tool
except ImportError as exc:  # pragma: no cover – ensured in eval env
    raise ImportError(
        "The 'smolagents' package is required at evaluation time. Install it with `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific logic (imported from our augmented toolset)
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_companies,
    get_company_id,
    list_divisions_for_company,
    get_division_staff_count,
    compute_sum,
    compute_percentage_change,
    get_misc_expenses,  # decoy
)

# ---------------------------------------------------------------------------
# Tool wrappers – **ALL** must include full type hints for smolagents
# ---------------------------------------------------------------------------


@_make_tool
def list_companies_tool() -> List[str]:
    """Return all company names present in the synthetic database.

    Returns:
        list[str]: Alphabetically-sorted company names.
    """
    return list_companies()


@_make_tool
def get_company_id_tool(company_name: str) -> int:
    """Translate a company name into its internal numeric identifier.

    Args:
        company_name: Exact company name (e.g. "Goldman Sachs").

    Returns:
        int: Primary-key *company_id* used by other tools.
    """
    return get_company_id(company_name)


@_make_tool
def list_divisions_for_company_tool(company_id: int) -> List[Tuple[int, str]]:
    """List all divisions for a particular company.

    Args:
        company_id: Numeric identifier returned by ``get_company_id_tool``.

    Returns:
        list[tuple[int, str]]: Tuples of ``(division_id, division_name)``.
    """
    return list_divisions_for_company(company_id)


@_make_tool
def get_division_staff_count_tool(division_id: int, year: int) -> int:
    """Return the staff head-count for a division in a given fiscal year.

    Args:
        division_id: Identifier of the division.
        year: Fiscal year of interest (e.g. 2013).

    Returns:
        int: Number of employees at year-end.
    """
    return get_division_staff_count(division_id, year)


@_make_tool
def compute_sum_tool(numbers: List[int]) -> int:
    """Compute the arithmetic sum of a list of integers.

    Args:
        numbers: List of integers to add.

    Returns:
        int: Sum of the provided integers.
    """
    return compute_sum(numbers)


@_make_tool
def compute_percentage_change_tool(new_value: int, old_value: int, decimals: int = 1) -> str:
    """Calculate the percentage change between two numeric values.

    Args:
        new_value: The later / current value.
        old_value: The earlier / baseline value.
        decimals: Number of decimal places to round to (default ``1``).

    Returns:
        str: Formatted percentage string, e.g. "1.5%".
    """
    return compute_percentage_change(new_value, old_value, decimals)


# ---------------------------  Decoy tool  -----------------------------------


@_make_tool
def get_misc_expenses_tool(company_id: int, year: int) -> List[Tuple[str, float]]:
    """Return miscellaneous expense categories for a company and year.

    *Not required* for answering the staff-percentage question – included as a distraction.

    Args:
        company_id: Target company's numeric ID.
        year: Fiscal year.

    Returns:
        list[tuple[str, float]]: Tuples of ``(category, amount_mn)``.
    """
    return get_misc_expenses(company_id, year)


# ---------------------------------------------------------------------------
# Helper to build a configured ToolCallingAgent
# ---------------------------------------------------------------------------

def build_agent(
    model_name: str = "gpt-3.5-turbo-0613",
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> ToolCallingAgent:
    """Instantiate a *smolagents* ToolCallingAgent wired to our tools.

    Args:
        model_name: OpenAI chat-model to use.
        api_key: OpenAI API key.
        api_base: Optional alternative OpenAI base URL.

    Returns:
        ToolCallingAgent: Ready-to-run agent instance.
    """

    tool_objects = [
        list_companies_tool,
        get_company_id_tool,
        list_divisions_for_company_tool,
        get_division_staff_count_tool,
        compute_sum_tool,
        compute_percentage_change_tool,
        # decoy
        get_misc_expenses_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    agent = ToolCallingAgent(
        tools=tool_objects,
        model=model,
        max_steps=12,
        verbosity_level=20,  # include tool calls in verbose trace
        return_full_result=True,
    )
    return agent


# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------

def main() -> None:  # noqa: D401 – simple script entry
    """Run the LLM agent on the provided system prompt and save its outputs."""

    parser = argparse.ArgumentParser(description="Run the financial QA agent on the supplied system prompt.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file")
    parser.add_argument("--output", required=True, help="File to write the agent's final answer")
    parser.add_argument("--output_verbose", required=True, help="JSON file with the agent's reasoning / tool history")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Name of the OpenAI chat model to use")
    parser.add_argument("--api_key", default=None, help="OpenAI API key")
    parser.add_argument("--api_base", default=None, help="Optional custom OpenAI base URL")
    args = parser.parse_args()

    # 1️⃣  Read system prompt
    system_prompt: str = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build & run agent
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    agent_result = agent.run(system_prompt)
    final_answer: str = agent_result.output.strip()

    # 3️⃣  Persist outputs for evaluation
    Path(args.output).write_text(final_answer)

    # Convert messages to strings so they are JSON-serialisable
    verbose_payload: Dict[str, Any] = {
        "answer": final_answer,
        "messages": [str(m) for m in agent_result.messages],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()