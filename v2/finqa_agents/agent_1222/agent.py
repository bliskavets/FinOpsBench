import argparse
import json
from pathlib import Path
from typing import Any, Dict, List, Optional

# ---------------------------------------------------------------------------
# External dependency: smolagents
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool
except ImportError as exc:  # pragma: no cover – available in eval environment
    raise ImportError(
        "The 'smolagents' package is required to run the agent. "
        "Install it with `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific helper functions implemented in *tools_augmented.py*
# ---------------------------------------------------------------------------
import tools_augmented as ta  # synthetic-DB abstraction layer

# ---------------------------------------------------------------------------
# TOOL WRAPPERS – every wrapper *must* specify an explicit return-type hint so
# that smolagents can generate the JSON schema sent to the LLM.
# ---------------------------------------------------------------------------


@tool
def list_acquisitions_by_year_tool(year: int) -> List[Dict[str, Any]]:
    """Return metadata for all acquisitions that occurred in *year*.

    Args:
        year: Calendar year, e.g. ``2007``.

    Returns:
        A list where each element is a dictionary with keys ``id``,
        ``purchase_date`` (ISO string) and ``description``.
    """
    return ta.list_acquisitions_by_year(year)


@tool
def get_purchase_month_tool(acquisition_id: int) -> int:
    """Return the numeric month (1–12) in which the acquisition closed.

    Args:
        acquisition_id: Primary-key identifier of the acquisition row.

    Returns:
        Integer month (1 = January … 12 = December).
    """
    return ta.get_purchase_month(acquisition_id)


@tool
def get_total_price_million_tool(acquisition_id: int) -> float:
    """Return the total purchase price (millions USD) for an acquisition.

    Args:
        acquisition_id: Primary-key of the acquisition.

    Returns:
        Total purchase price expressed in **millions** of USD.
    """
    return ta.get_total_price_million(acquisition_id)


@tool
def get_allocation_amount_million_tool(acquisition_id: int, category_name: str) -> Optional[float]:
    """Return the amount allocated to *category_name* within an acquisition.

    Args:
        acquisition_id: Primary-key of the acquisition.
        category_name: Exact name of the allocation category – e.g.
            "In-Service Real Estate Assets".

    Returns:
        Allocation amount in millions of USD, or ``None`` if the category is
        not recorded for the chosen acquisition.
    """
    return ta.get_allocation_amount_million(acquisition_id, category_name)


# -------------------- Supplementary / distractor tools --------------------


@tool
def list_distinct_categories_tool() -> List[str]:
    """Return all distinct allocation-category names present in the database.

    Returns:
        Alphabetically-sorted list of category names.
    """
    return ta.list_distinct_categories()


@tool
def average_allocation_amount_tool(year: int, category_name: str) -> Optional[float]:
    """Return the *average* allocation to a category across one year (decoy).

    Args:
        year: Calendar year (e.g. 2007).
        category_name: Allocation category name.

    Returns:
        Average allocation amount in millions of USD, or ``None`` if no rows
        match the filter.
    """
    return ta.average_allocation_amount(year, category_name)


@tool
def list_acquisitions_by_city_tool(city: str) -> List[int]:
    """Return acquisition IDs for transactions that closed in *city* (decoy).

    Args:
        city: Case-sensitive city name, for example ``"Houston"``.

    Returns:
        A sorted list of acquisition IDs.
    """
    return ta.list_acquisitions_by_city(city)


# ---------------------------------------------------------------------------
# Agent factory – builds a ToolCallingAgent wired with the above wrappers
# ---------------------------------------------------------------------------

def _build_agent(
    model_name: str = "gpt-3.5-turbo-0613",
    *,
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> ToolCallingAgent:
    """Create and configure the ``ToolCallingAgent`` instance."""

    tool_objs = [
        list_acquisitions_by_year_tool,
        get_purchase_month_tool,
        get_total_price_million_tool,
        get_allocation_amount_million_tool,
        list_distinct_categories_tool,
        average_allocation_amount_tool,
        list_acquisitions_by_city_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tool_objs,
        model=model,
        max_steps=12,
        verbosity_level=20,  # include tool-call annotations in the context
        return_full_result=True,
    )


# ---------------------------------------------------------------------------
# CLI entry-point – runs the agent and writes outputs to disk
# ---------------------------------------------------------------------------

def main() -> None:
    """Run the agent with a system prompt and persist both answer and trace."""

    parser = argparse.ArgumentParser(description="Run the finance QA agent with tool support.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file.")
    parser.add_argument("--output", required=True, help="File where the agent's final answer will be written.")
    parser.add_argument("--output_verbose", required=True, help="JSON file capturing the full agent run (reasoning & tool calls).")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="OpenAI chat-model name.")
    parser.add_argument("--api_key", default=None, help="OpenAI API key.")
    parser.add_argument("--api_base", default=None, help="Optional non-default OpenAI base URL.")
    args = parser.parse_args()

    # 1️⃣  Read system prompt
    system_prompt = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build & run the agent
    agent = _build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    run_result = agent.run(system_prompt)
    final_answer: str = run_result.output.strip()

    # 3️⃣  Persist outputs
    Path(args.output).write_text(final_answer)

    verbose_payload: Dict[str, Any] = {
        "answer": final_answer,
        "messages": run_result.messages,
    }
    # Ensure everything is JSON-serialisable (fallback to str)
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2, default=str))


if __name__ == "__main__":
    main()
