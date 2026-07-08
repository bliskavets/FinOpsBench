import argparse
import json
from pathlib import Path
from typing import Any, Dict, List, Optional

# ---------------------------------------------------------------------------
# External dependency ----------------------------------------------------------------
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as make_tool
except ImportError as exc:  # pragma: no cover
    raise ImportError(
        "The 'smolagents' package is required for running the agent. "
        "Install it via:  pip install smolagents"
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific logic pulled from the augmented toolbox
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_reorg_categories_for_year,
    get_total_charges,
    get_total_credits,
    get_net_reorg_amount,
    compute_percentage_change,
    percentage_change_for_category,
    get_categories_sorted_by_net,
)

###############################################################################
# Wrapper tools – EVERY callable must have a fully-specified Google-style
# docstring so that *smolagents* can auto-derive a JSON schema from it.
###############################################################################


@make_tool
def list_reorg_categories_for_year_tool(year: int) -> List[str]:
    """List every re-organisation item category that has data for *year*.

    Args:
        year: The fiscal year to inspect (e.g. ``2013``).

    Returns:
        A list with the exact category names (case-preserved) that have either
        charges or credits recorded in the specified fiscal year.
    """
    return list_reorg_categories_for_year(year)


@make_tool
def get_total_charges_tool(year: int, category_exact_name: str) -> float:
    """Return the *gross* charges booked for *category_exact_name* in *year*.

    Args:
        year: Fiscal year (e.g. ``2013``).
        category_exact_name: The exact text that identifies the category in the
            database (case-insensitive match is accepted).

    Returns:
        The total charges (positive value, in millions of USD) for the given
        *(year, category)* pair.  If no entry exists, ``0.0`` is returned.
    """
    return get_total_charges(year, category_exact_name)


@make_tool
def get_total_credits_tool(year: int, category_exact_name: str) -> float:
    """Return the *gross* credits/offsets for *category_exact_name* in *year*.

    Args:
        year: Fiscal year (e.g. ``2012``).
        category_exact_name: Exact category label as stored in the DB.

    Returns:
        Credits amount (positive number, in millions of USD).  ``0.0`` if the
        pair has no credit rows.
    """
    return get_total_credits(year, category_exact_name)


@make_tool
def get_net_reorg_amount_tool(year: int, category_exact_name: str) -> float:
    """Return *net* re-organisation amount for *(year, category)*.

    Net amount = charges − credits.

    Args:
        year: Fiscal year.
        category_exact_name: Exact category label.

    Returns:
        Net amount (in millions of USD).
    """
    return get_net_reorg_amount(year, category_exact_name)


@make_tool
def compute_percentage_change_tool(new_val: float, old_val: float, precision: int = 1) -> str:
    """Compute the percentage change from *old_val* ➜ *new_val*.

    Args:
        new_val: The newer value.
        old_val: The reference (older) value.
        precision: Number of decimal places to keep.  Defaults to ``1``.

    Returns:
        Formatted percentage string such as "-83.6%".
    """
    return compute_percentage_change(new_val, old_val, precision)


@make_tool
def percentage_change_for_category_tool(
    category_exact_name: str,
    year_new: int,
    year_old: int,
    precision: int = 1,
) -> str:
    """Convenience helper: percentage change for a category between two years.

    Internally calls ``get_net_reorg_amount`` for each year followed by
    ``compute_percentage_change``.

    Args:
        category_exact_name: Exact DB label of the category.
        year_new: The later year (numerator in the % change calculation).
        year_old: The earlier year (denominator).
        precision: Number of decimals in the returned string. Default is ``1``.

    Returns:
        Percentage change formatted as a string with a percent sign.
    """
    return percentage_change_for_category(category_exact_name, year_new, year_old, precision)


@make_tool
def get_categories_sorted_by_net_tool(
    year: int,
    *,
    descending: bool = True,
    limit: Optional[int] = None,
) -> List[tuple]:
    """Return categories with their net amounts for *year*, sorted by value.

    Args:
        year: Fiscal year.
        descending: If ``True`` (default) sorts from largest to smallest.
        limit: Optional cap on the number of rows returned.

    Returns:
        A list of tuples ``(category_name, net_amount)``.
    """
    return get_categories_sorted_by_net(year, descending=descending, limit=limit)


###############################################################################
# Agent factory
###############################################################################

def build_agent(
    model_name: str = "gpt-3.5-turbo-0613",
    *,
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> ToolCallingAgent:
    """Create and return a ``ToolCallingAgent`` wired to the wrappers above."""

    tools = [
        list_reorg_categories_for_year_tool,
        get_total_charges_tool,
        get_total_credits_tool,
        get_net_reorg_amount_tool,
        compute_percentage_change_tool,
        percentage_change_for_category_tool,
        get_categories_sorted_by_net_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tools,
        model=model,
        max_steps=12,
        verbosity_level=20,  # include internal reasoning in verbose output
        return_full_result=True,
    )


###############################################################################
# Helper for JSON serialisation of ChatMessage objects
###############################################################################

def _serialise_messages(messages) -> List[Dict[str, Any]]:
    """Convert a list of ChatMessage objects into JSON-serialisable dicts."""

    serialised = []
    for m in messages:
        msg_dict: Dict[str, Any] = {
            "role": getattr(m, "role", None),
            "content": getattr(m, "content", None),
        }
        if getattr(m, "name", None) is not None:
            msg_dict["name"] = m.name
        if getattr(m, "function_call", None) is not None:
            msg_dict["function_call"] = str(m.function_call)
        serialised.append(msg_dict)
    return serialised


###############################################################################
# CLI entry-point
###############################################################################

def main() -> None:  # noqa: D401
    """Execute the LLM agent on a system prompt and save its outputs."""

    parser = argparse.ArgumentParser(description="Run the financial Q&A agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file")
    parser.add_argument("--output", required=True, help="File where the agent's final answer will be written")
    parser.add_argument(
        "--output_verbose", required=True, help="JSON file storing the agent's reasoning & tool history"
    )
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="OpenAI chat-model name to use")
    parser.add_argument("--api_key", default=None, help="OpenAI API key (if needed)")
    parser.add_argument("--api_base", default=None, help="Custom OpenAI base URL (optional)")
    args = parser.parse_args()

    # 1️⃣  Load system prompt
    system_prompt: str = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build and run the agent
    agent: ToolCallingAgent = build_agent(
        model_name=args.model_name, api_key=args.api_key, api_base=args.api_base
    )

    agent_result = agent.run(system_prompt)
    final_answer: str = agent_result.output.strip()

    verbose_payload: Dict[str, Any] = {
        "output": final_answer,
        "messages": _serialise_messages(agent_result.messages),
    }

    # 3️⃣  Persist results
    Path(args.output).write_text(final_answer, encoding="utf-8")
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, ensure_ascii=False, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()