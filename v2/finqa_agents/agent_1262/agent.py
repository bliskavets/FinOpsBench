import argparse
import json
from pathlib import Path
from typing import List, Optional

# ---------------------------------------------------------------------------
# Third-party imports – the evaluation environment provides *smolagents*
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
# Domain-specific logic – import the *augmented* tool-set and expose each
# function through a thin wrapper that contains a **fully-documented**
# docstring (Google-style).  *smolagents* creates the JSON function-schema
# directly from these docstrings; therefore every **argument** must have an
# explicit description under an "Args:" section and the return-value under a
# "Returns:" section.
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_liability_categories,
    get_category_id_by_name,
    get_liability_amount,
    get_precalculated_total_liabilities,
    get_all_liability_amounts_for_year,
    get_quarterly_liability_amount,
    get_total_quarterly_environmental_liabilities,
)

###############################################################################
# Helper wrappers (decorated with @make_tool so that *smolagents* can inspect
# the signature and the docstring and build the correct JSON schema).
###############################################################################

@make_tool
def list_liability_categories_tool() -> List[str]:
    """Return every liability-category name present in the database.

    Returns:
        List[str]: A list of all category names sorted alphabetically.
    """

    return list_liability_categories()


@make_tool
def get_category_id_by_name_tool(category_name: str) -> Optional[int]:
    """Resolve a category name to its internal *category_id*.

    Args:
        category_name (str): Human-readable name of the regulatory-liability
            category (e.g. "income taxes recovered through rates").  The match
            is case-insensitive.

    Returns:
        Optional[int]: The unique integer *category_id* used internally by the
            database, or ``None`` if the name is not found.
    """

    return get_category_id_by_name(category_name)


@make_tool
def get_liability_amount_tool(year: int, category_id: int) -> Optional[float]:
    """Fetch the dollar amount for a specific (**year**, **category**) pair.

    Args:
        year (int): Fiscal year of interest (e.g. 2017).
        category_id (int): Surrogate key obtained via
            ``get_category_id_by_name_tool``.

    Returns:
        Optional[float]: Amount (in *millions* of U.S. dollars).  Returns
            ``None`` when the combination is not present in the database.
    """

    return get_liability_amount(year, category_id)


@make_tool
def get_precalculated_total_liabilities_tool(year: int) -> Optional[float]:
    """Return the company-reported *total regulatory liabilities* for a year.

    Args:
        year (int): Fiscal year (e.g. 2017).

    Returns:
        Optional[float]: Total regulatory liabilities (in millions of USD) if
            available, else ``None``.
    """

    return get_precalculated_total_liabilities(year)


@make_tool
def get_all_liability_amounts_for_year_tool(year: int) -> dict:
    """Return **all** liability amounts for the given year.

    Args:
        year (int): Fiscal year (e.g. 2017).

    Returns:
        dict: Mapping of ``{category_name: amount}`` where *amount* is in
            millions of U.S. dollars.
    """

    return get_all_liability_amounts_for_year(year)


# ---------------------------------------------------------------------------
# Distraction / supplementary tools – fully functional but unnecessary for the
# optimal solution path.  Still need complete docstrings so the schema builds.
# ---------------------------------------------------------------------------

@make_tool
def get_quarterly_liability_amount_tool(year: int, quarter: str, category_name: str) -> Optional[float]:
    """Quarter-level liability amount for a given category.

    Args:
        year (int): Fiscal year (e.g. 2017).
        quarter (str): One of "Q1", "Q2", "Q3", "Q4" (case-insensitive).
        category_name (str): Human-readable category name.

    Returns:
        Optional[float]: Liability amount for that quarter (in millions of USD)
            or ``None`` if the combination is not found.
    """

    return get_quarterly_liability_amount(year, quarter, category_name)


@make_tool
def get_total_quarterly_environmental_liabilities_tool(year: int) -> float:
    """Sum of environmental-remediation liabilities across quarters.

    Args:
        year (int): Fiscal year (e.g. 2017).

    Returns:
        float: Annual total of quarterly environmental-remediation liabilities
            (in millions of USD).  Returns ``0.0`` if no data exist.
    """

    return get_total_quarterly_environmental_liabilities(year)


###############################################################################
# Agent factory
###############################################################################

def build_agent(
    model_name: str = "gpt-3.5-turbo-0613",
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> ToolCallingAgent:
    """Instantiate a *ToolCallingAgent* wired to the wrappers above.

    Args:
        model_name (str, optional): Underlying chat-model name. Defaults to
            ``gpt-3.5-turbo-0613``.
        api_key (str, optional): OpenAI API key, if required.
        api_base (str, optional): Alternative OpenAI endpoint.

    Returns:
        ToolCallingAgent: Configured agent ready to execute.
    """

    tool_list = [
        list_liability_categories_tool,
        get_category_id_by_name_tool,
        get_liability_amount_tool,
        get_precalculated_total_liabilities_tool,
        get_all_liability_amounts_for_year_tool,
        get_quarterly_liability_amount_tool,
        get_total_quarterly_environmental_liabilities_tool,
    ]

    llm_model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    agent = ToolCallingAgent(
        tools=tool_list,
        model=llm_model,
        max_steps=12,            # generous budget
        verbosity_level=20,      # include tool traces in verbose file
        return_full_result=True, # needed to save reasoning chain
    )
    return agent


###############################################################################
# CLI entry-point
###############################################################################

def main() -> None:
    parser = argparse.ArgumentParser(description="Run the synthetic-finance QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file")
    parser.add_argument("--output", required=True, help="File where the agent's final answer will be written")
    parser.add_argument(
        "--output_verbose",
        required=True,
        help="JSON file capturing the agent's full reasoning & tool-call history",
    )
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat model name for OpenAI backend")
    parser.add_argument("--api_key", default=None, help="OpenAI API key (if needed)")
    parser.add_argument("--api_base", default=None, help="Alternate OpenAI API base URL (optional)")
    args = parser.parse_args()

    # 1️⃣  Read the system prompt (domain context + question + tool catalogue)
    system_prompt: str = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build the agent and run it on the prompt
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    result = agent.run(system_prompt)

    # 3️⃣  Persist outputs
    Path(args.output).write_text(result.output.strip())

    verbose_payload = {
        "final_answer": result.output,
        "messages": [m.as_dict() if hasattr(m, "as_dict") else str(m) for m in result.messages],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
