import argparse
import json
from pathlib import Path
from typing import Optional, List, Any, Dict

# ---------------------------------------------------------------------------
# External dependency: smolagents ------------------------------------------------
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as make_tool
except ImportError as exc:  # pragma: no cover – the evaluation infra must supply the pkg
    raise ImportError(
        "The 'smolagents' package is required to run the agent. "
        "Install it via `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific low-level functions (implemented in tools_augmented.py)
# ---------------------------------------------------------------------------
from tools_augmented import (
    get_year_id,
    get_debt_category_id,
    get_debt_maturity_amount,
    get_debt_total_amount,
    list_debt_categories,
    list_year_labels,
    summarise_interest_rate_derivatives,
)

###############################################################################
# Wrapper helpers – we annotate every callable with @make_tool so the LLM can
# invoke it.  Each docstring **must** include an Args / Returns section because
# `smolagents` automatically derives a JSON schema from the docstring.
###############################################################################

@make_tool
def get_year_id_tool(year_label: str) -> int:
    """Return the internal identifier for a given year label.

    Args:
        year_label: A year label exactly as stored in the database, for
            example "2015" or "thereafter".

    Returns:
        The surrogate primary-key integer that represents this year inside the
        database.
    """
    return get_year_id(year_label)


@make_tool
def get_debt_category_id_tool(category_name: str) -> int:
    """Return the internal identifier for a debt category.

    Args:
        category_name: The debt category name (e.g. "non-recourse", "recourse").

    Returns:
        The surrogate integer primary-key used inside the database for that
        category.
    """
    return get_debt_category_id(category_name)


@make_tool
def get_debt_maturity_amount_tool(year_id: int, category_id: int) -> int:
    """Return how much debt matures in a given year for a given category.

    Args:
        year_id: The numeric ID obtained via `get_year_id_tool`.
        category_id: The numeric ID obtained via `get_debt_category_id_tool`.

    Returns:
        Amount of debt maturing in *USD millions* for the specified combination
        of year and category.
    """
    return get_debt_maturity_amount(year_id, category_id)


@make_tool
def get_debt_total_amount_tool(category_id: int) -> int:
    """Return total outstanding debt for a category.

    Args:
        category_id: The numeric ID for the desired debt category.

    Returns:
        Total outstanding amount (USD millions) for that category.
    """
    return get_debt_total_amount(category_id)


# ----------------------------- Helper / info tools ---------------------------

@make_tool
def list_debt_categories_tool() -> List[str]:
    """List all debt category names available in the database.

    Returns:
        A list of category names sorted alphabetically.
    """
    return list_debt_categories()


@make_tool
def list_year_labels_tool() -> List[str]:
    """List all year labels stored in the database.

    Returns:
        A list containing year labels such as "2012", "2013", … "thereafter".
    """
    return list_year_labels()


@make_tool
def summarise_interest_rate_derivatives_tool() -> List[tuple]:
    """Return a summary of interest-rate derivative positions (distraction).

    Returns:
        A list of tuples `(type, notional_millions, fixed_rate, expiry_year)`.
        This information is *not* necessary for answering the target question
        but is exposed to create a more realistic, noisy environment.
    """
    return summarise_interest_rate_derivatives()


# Registry of all tools – makes it easy to pass to the agent builder ----------
TOOLS = [
    get_year_id_tool,
    get_debt_category_id_tool,
    get_debt_maturity_amount_tool,
    get_debt_total_amount_tool,
    list_debt_categories_tool,
    list_year_labels_tool,
    summarise_interest_rate_derivatives_tool,
]

# ---------------------------------------------------------------------------
# Helper to build a ToolCallingAgent instance
# ---------------------------------------------------------------------------

def build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Construct a ToolCallingAgent wired to our tool registry.

    Args:
        model_name: Identifier of the chat model (e.g. "gpt-3.5-turbo-0613").
        api_key: API key for the model provider (OpenAI-compatible).
        api_base: Optional custom base URL (for Azure / proxy setups).

    Returns:
        A configured `ToolCallingAgent` ready to `run()` with a system prompt.
    """
    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)
    agent = ToolCallingAgent(
        tools=TOOLS,
        model=model,
        max_steps=10,
        verbosity_level=1,  # concise; full trace captured separately
        return_full_result=True,
    )
    return agent


# ---------------------------------------------------------------------------
# CLI entry-point -------------------------------------------------------------
# ---------------------------------------------------------------------------

def main() -> None:
    parser = argparse.ArgumentParser(description="Run the financial reasoning agent with tool support.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system-prompt text file")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="OpenAI chat model ID")
    parser.add_argument("--api_key", default=None, help="API key for the model provider")
    parser.add_argument("--api_base", default=None, help="Optional custom API base URL")
    parser.add_argument("--output", required=True, help="File to write the agent's final answer")
    parser.add_argument("--output_verbose", required=True, help="JSON file to dump verbose run trace")
    args = parser.parse_args()

    # 1️⃣  Load system prompt
    system_prompt = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build & run agent
    agent = build_agent(args.model_name, args.api_key, args.api_base)
    result = agent.run(system_prompt)

    # 3️⃣  Persist plain answer
    Path(args.output).write_text(result.output.strip())

    # 4️⃣  Persist verbose trace (ensure JSON-serialisable)
    verbose_payload: Dict[str, Any] = {
        "answer": result.output,
        "messages": [m.model_dump() if hasattr(m, "model_dump") else str(m) for m in result.messages],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
