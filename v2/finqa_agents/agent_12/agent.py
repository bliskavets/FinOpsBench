import argparse
import json
from pathlib import Path
from typing import List, Optional

# ---------------------------------------------------------------------------
# smolagents – the light-weight agentic framework used in this benchmark
# ---------------------------------------------------------------------------
try:
    from smolagents import Tool, ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _smol_tool
except ImportError as exc:  # pragma: no cover
    raise ImportError(
        "The 'smolagents' package is required for agent.py but is not installed."
    ) from exc

# ---------------------------------------------------------------------------
# Domain specific helpers – wrappers around the augmented synthetic DB API
# ---------------------------------------------------------------------------
import tools_augmented as _db

###############################################################################
# Helper: thin decorator that converts a normal python function into a         #
#          smolagents.Tool while preserving its docstring.                     #
###############################################################################

def _make_tool(fn):  # noqa: D401 – internal helper
    """Wrap *fn* as a smolagents.Tool.

    Parameters
    ----------
    fn : Callable
        The plain python function to wrap.
    """

    return _smol_tool(fn)


# ---------------------------------------------------------------------------
# TOOL DEFINITIONS (only what is referenced in the prompt/plan)               #
# Each docstring **must** fully describe its parameters so that smolagents    #
# can derive a JSON schema – otherwise an exception is raised.                #
# ---------------------------------------------------------------------------

@_make_tool
def find_category_id_tool(category_name: str) -> int:
    """Return the internal identifier of a financial category.

    Args:
        category_name: The *exact* name of the category (case-insensitive),
            e.g. "Reorganisation items".

    Returns:
        The integer ID used internally by the database to represent the
        requested category.
    """

    return _db.find_category_id(category_name)


@_make_tool
def list_categories_tool() -> List[str]:
    """List all high-level financial categories present in the database.

    Returns:
        A list of category names sorted alphabetically.
    """

    return _db.list_categories()


@_make_tool
def get_category_total_by_id_tool(category_id: int, fiscal_year: int) -> float:
    """Fetch the total amount booked for a category in a given year.

    Args:
        category_id: The numerical ID of the category (see
            `find_category_id_tool`).
        fiscal_year: Four-digit fiscal year, e.g. **2013**.

    Returns:
        The subtotal for that category expressed in *millions of USD*.
    """

    return _db.get_category_total_by_id(category_id, fiscal_year)


@_make_tool
def find_line_item_id_tool(item_name: str) -> int:
    """Return the internal identifier of a specific disclosure line item.

    Args:
        item_name: The line-item wording as it appears in the filing (case
            insensitive), e.g. "labor-related deemed claim".

    Returns:
        The integer ID associated with the requested line item.
    """

    return _db.find_line_item_id(item_name)


@_make_tool
def list_line_items_in_category_tool(category_name: str) -> List[str]:
    """Enumerate all line items that belong to a given category.

    Args:
        category_name: Name of the category (case-insensitive).

    Returns:
        Alphabetically sorted list of line-item names.
    """

    return _db.list_line_items_in_category(category_name)


@_make_tool
def get_item_amount_by_id_tool(item_id: int, fiscal_year: int) -> float:
    """Return the amount for a specific line item in a fiscal year.

    Args:
        item_id: Numerical ID of the line item (see `find_line_item_id_tool`).
        fiscal_year: Four-digit year, e.g. 2013.

    Returns:
        Monetary amount (millions of USD) booked for that item in the year.
    """

    return _db.get_item_amount_by_id(item_id, fiscal_year)


# ----------------------------  NOISE TOOLS  ---------------------------------
# These tools are included because the system prompt mentions them; they are
# *not* required for the optimal reasoning chain but serve as distractors.   #
# ---------------------------------------------------------------------------

@_make_tool
def get_fx_rate_tool(currency_code: str) -> float:
    """Return the year-end FX rate for a given currency.

    Args:
        currency_code: Three-letter ISO code, e.g. "EUR".

    Returns:
        Units of local currency per USD at year end.
    """

    return _db.get_fx_rate(currency_code)


@_make_tool
def list_currencies_tool() -> List[str]:
    """List all currency codes present in the FX-rate table.

    Returns:
        Alphabetically sorted list of ISO currency codes (strings).
    """

    return _db.list_currencies()


###############################################################################
# Agent factory                                                               #
###############################################################################

def _build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Instantiate a ToolCallingAgent wired up with every tool defined above.

    Args:
        model_name: Identifier of the chat model (e.g. "gpt-3.5-turbo-0613").
        api_key: API key for the model provider, if required.
        api_base: Alternative base URL for the model endpoint, if any.

    Returns:
        A configured `ToolCallingAgent` ready to run.
    """

    tool_registry: List[Tool] = [
        find_category_id_tool,
        list_categories_tool,
        get_category_total_by_id_tool,
        find_line_item_id_tool,
        list_line_items_in_category_tool,
        get_item_amount_by_id_tool,
        get_fx_rate_tool,
        list_currencies_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tool_registry,
        model=model,
        max_steps=8,
        verbosity_level=20,
        return_full_result=True,
    )


###############################################################################
# Main CLI – conforms to the benchmark specification                          #
###############################################################################

def main() -> None:  # noqa: D401 – simple CLI wrapper
    parser = argparse.ArgumentParser(description="Run the synthetic-finance QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system-prompt text file")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat model to use")
    parser.add_argument("--api_key", default=None, help="API key for the model provider")
    parser.add_argument("--api_base", default=None, help="Alternative API base URL, if any")
    parser.add_argument("--output", required=True, help="File to write the agent's final answer")
    parser.add_argument("--output_verbose", required=True, help="JSON file for the verbose run log")
    args = parser.parse_args()

    # 1️⃣  Read system prompt
    system_prompt = Path(args.system_prompt_file).read_text(encoding="utf-8")

    # 2️⃣  Build and run the agent
    agent = _build_agent(args.model_name, api_key=args.api_key, api_base=args.api_base)
    outcome = agent.run(system_prompt)

    # 3️⃣  Persist results
    Path(args.output).write_text(outcome.output.strip(), encoding="utf-8")
    Path(args.output_verbose).write_text(
        json.dumps(outcome, default=str, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )


if __name__ == "__main__":
    main()