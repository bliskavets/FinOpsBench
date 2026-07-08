import argparse
import json
from pathlib import Path
from typing import List, Tuple, Optional

# ---------------------------------------------------------------------------
# Third-party dependency – available in the evaluation environment
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _tool
except ImportError as exc:  # pragma: no cover
    raise ImportError(
        "The 'smolagents' package is required but missing. Install via 'pip install smolagents'."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific business logic (augmented toolset)
# ---------------------------------------------------------------------------
from tools_augmented import (
    fetch_fiscal_year_id,
    fetch_obligation_category_id,
    fetch_obligation_amount,
    compute_percentage_increase,
    list_obligation_categories,
    list_available_years,
    get_total_obligations_for_year,
    get_top_debt_years,
    get_random_irrelevant_fact,
)

###############################################################################
# Wrap each domain function in a smolagents Tool so they become callable by
# the language-model agent.  EACH TOOL **must** have a docstring that documents
# its parameters – otherwise smolagents will raise an exception when it tries
# to auto-generate a JSON schema.                                                    
###############################################################################

@_tool
def fetch_fiscal_year_id_tool(year: int) -> int:
    """Return the internal primary-key identifier for *year*.

    Args:
        year: Calendar year, e.g. ``2009``.

    Returns:
        The surrogate key (``year_id``) used internally in the database.
    """
    return fetch_fiscal_year_id(year)


@_tool
def fetch_obligation_category_id_tool(category_name: str) -> int:
    """Return the internal primary-key identifier for an obligation category.

    Args:
        category_name: Name such as ``"operating lease obligations"``.

    Returns:
        The surrogate key (``category_id``) for *category_name*.
    """
    return fetch_obligation_category_id(category_name)


@_tool
def fetch_obligation_amount_tool(year_id: int, category_id: int) -> float:
    """Return the obligation amount (in millions USD).

    Args:
        year_id: Internal year identifier obtained from ``fetch_fiscal_year_id``.
        category_id: Internal category identifier obtained from
            ``fetch_obligation_category_id``.

    Returns:
        Amount, expressed in **millions** of USD.
    """
    return fetch_obligation_amount(year_id, category_id)


@_tool
def compute_percentage_increase_tool(old_amount: float, new_amount: float) -> float:
    """Compute percentage increase from *old_amount* to *new_amount*.

    Args:
        old_amount: Starting value (denominator).
        new_amount: Ending value (numerator).

    Returns:
        The percentage increase (positive or negative) as a float, **not** formatted.
    """
    return compute_percentage_increase(old_amount, new_amount)

# ---------------------------------------------------------------------------
# Supplementary / distractor tools – perfectly valid but *not* required for
# the optimal reasoning chain.  They nevertheless must have proper docstrings.
# ---------------------------------------------------------------------------


@_tool
def list_obligation_categories_tool() -> List[str]:
    """List all obligation category names stored in the database.

    Returns:
        Alphabetically-sorted list of category names.
    """
    return list_obligation_categories()


@_tool
def list_available_years_tool() -> List[int]:
    """Return every fiscal year present in the database.

    Returns:
        Ascending list of calendar years.
    """
    return list_available_years()


@_tool
def get_total_obligations_for_year_tool(year: int) -> float:
    """Return the **total** of all contractual obligations for *year*.

    Args:
        year: Calendar year, e.g. ``2010``.

    Returns:
        Sum of obligation amounts across all categories (millions USD).
    """
    return get_total_obligations_for_year(year)


@_tool
def get_top_debt_years_tool(top_n: int = 3) -> List[Tuple[int, float]]:
    """Return the years with the highest long-term debt obligations.

    Args:
        top_n: How many top years to return (default 3).

    Returns:
        List of ``(year, amount_million)`` tuples ordered by **descending** amount.
    """
    return get_top_debt_years(top_n)


@_tool
def get_random_irrelevant_fact_tool() -> str:
    """Return a random fun fact that is irrelevant to the numeric data.

    Returns:
        A whimsical string – pure distraction!
    """
    return get_random_irrelevant_fact()

###############################################################################
# Helper that constructs the ToolCallingAgent wired to all the above tools.
###############################################################################

def build_agent(
    model_name: str = "gpt-3.5-turbo-0613",
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> ToolCallingAgent:
    """Instantiate and configure a *smolagents* ToolCallingAgent.

    Args:
        model_name: Hugging Face or OpenAI chat-model identifier.
        api_key: API key for the LLM provider (if required).
        api_base: Alternative API base URL (optional; for self-hosted endpoints).

    Returns:
        Configured ``ToolCallingAgent`` ready for inference.
    """

    tool_objects = [
        fetch_fiscal_year_id_tool,
        fetch_obligation_category_id_tool,
        fetch_obligation_amount_tool,
        compute_percentage_increase_tool,
        # supplementary tools
        list_obligation_categories_tool,
        list_available_years_tool,
        get_total_obligations_for_year_tool,
        get_top_debt_years_tool,
        get_random_irrelevant_fact_tool,
    ]

    llm = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    agent = ToolCallingAgent(
        tools=tool_objects,
        model=llm,
        max_steps=12,  # the optimal solution needs ~6, leave some headroom
        verbosity_level=20,
        return_full_result=True,
    )
    return agent

###############################################################################
# CLI entry-point
###############################################################################

def main() -> None:  # pragma: no cover
    parser = argparse.ArgumentParser(description="Run the contractual-obligations QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system-prompt text file.")
    parser.add_argument("--output", required=True, help="File where the agent's final answer will be written.")
    parser.add_argument(
        "--output_verbose",
        required=True,
        help="JSON file where the agent's reasoning & tool-call history will be stored.",
    )
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat-model name to use.")
    parser.add_argument("--api_key", default=None, help="API key for the chosen LLM provider.")
    parser.add_argument("--api_base", default=None, help="Custom API base URL (optional).")
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # 1️⃣  Read system prompt
    # ------------------------------------------------------------------
    system_prompt = Path(args.system_prompt_file).read_text(encoding="utf-8")

    # ------------------------------------------------------------------
    # 2️⃣  Build and run agent
    # ------------------------------------------------------------------
    agent = build_agent(args.model_name, args.api_key, args.api_base)
    result = agent.run(system_prompt)
    final_answer: str = result.output.strip()

    # ------------------------------------------------------------------
    # 3️⃣  Persist outputs
    # ------------------------------------------------------------------
    Path(args.output).write_text(final_answer, encoding="utf-8")

    # For verbose output: attempt to serialise the full result.  Fallback to str().
    try:
        verbose_json = json.dumps(result.model_dump(), indent=2)
    except AttributeError:  # pydantic < v2 or other incompatibility
        verbose_json = json.dumps(result.__dict__, default=str, indent=2)

    Path(args.output_verbose).write_text(verbose_json, encoding="utf-8")


if __name__ == "__main__":
    main()
