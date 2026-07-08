import argparse
import json
from pathlib import Path
from typing import List, Optional

# ---------------------------------------------------------------------------
# third-party dependency: smolagents
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _make_tool
except ImportError as exc:  # pragma: no cover – surfaced if pkg missing
    raise ImportError(
        "The 'smolagents' package is required. Install it with:\n    pip install smolagents"
    ) from exc

# ---------------------------------------------------------------------------
# domain-specific helpers coming from our augmented toolset
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_all_entities,
    list_entities_by_category,
    resolve_entity_id,
    get_fiscal_year_end,
    get_cumulative_value_by_id,
    calculate_return_percentage,
    calculate_outperformance,
    compute_average_cumulative,  # <- intentional distractor
)

###############################################################################
# smolagents tool-wrappers – every PUBLIC tool must have a full docstring     #
# (summary, Args:, Returns:) so that smolagents can build a JSON schema.      #
###############################################################################

@_make_tool
def list_all_entities_tool() -> List[str]:
    """Return every entity name stored in the synthetic database.

    Args:
        None
    Returns:
        A list of entity names (companies, indices, etc.) in alphabetical order.
    """
    return list_all_entities()


@_make_tool
def list_entities_by_category_tool(category: str) -> List[str]:
    """Return all entity names that belong to *category*.

    Args:
        category: The category to filter by (e.g., "company", "index").
    Returns:
        A list of entity names that belong to the requested *category*.
    """
    return list_entities_by_category(category)


@_make_tool
def resolve_entity_id_tool(entity_name: str) -> Optional[int]:
    """Translate *entity_name* into its numeric identifier used inside the DB.

    Args:
        entity_name: The human-readable name of the entity.
    Returns:
        The numeric *entity_id* if the name exists, otherwise ``None``.
    """
    return resolve_entity_id(entity_name)


@_make_tool
def get_fiscal_year_end_tool(year: int) -> str:
    """Return the fiscal year-end date (always **YYYY-09-30**) for *year*.

    Args:
        year: Four-digit calendar year (e.g., 2010).
    Returns:
        A date string in ISO format representing September-30 of *year*.
    """
    return get_fiscal_year_end(year)


@_make_tool
def get_cumulative_value_by_id_tool(entity_id: int, cal_date: str) -> Optional[float]:
    """Retrieve the cumulative total-return value for an entity on a given date.

    Args:
        entity_id: Numeric identifier of the entity.
        cal_date:  Calendar date in ISO format (YYYY-MM-DD).
    Returns:
        The cumulative value (float) if present, else ``None``.
    """
    return get_cumulative_value_by_id(entity_id, cal_date)


@_make_tool
def calculate_return_percentage_tool(initial_value: float, final_value: float) -> float:
    """Calculate the total return percentage between *initial_value* and *final_value*.

    Args:
        initial_value: Cumulative value at the start of the period.
        final_value:   Cumulative value at the end of the period.
    Returns:
        The percentage return (*final* − *initial*).
    """
    return calculate_return_percentage(initial_value, final_value)


@_make_tool
def calculate_outperformance_tool(return_a: float, return_b: float) -> float:
    """Determine by how many percentage points *return_a* exceeds *return_b*.

    Args:
        return_a: The return (percentage points) of the first series.
        return_b: The return (percentage points) of the second series.
    Returns:
        The out-performance expressed in percentage points (return_a − return_b).
    """
    return calculate_outperformance(return_a, return_b)


@_make_tool
def compute_average_cumulative_tool(entity_name: str, start_year: int, end_year: int) -> Optional[float]:
    """Compute the average cumulative value across multiple fiscal year-ends.

    Provided as a *distractor* – not required for the optimal reasoning chain.

    Args:
        entity_name: Human-readable name of the entity.
        start_year:  First fiscal year (inclusive).
        end_year:    Last fiscal year (inclusive).
    Returns:
        The average cumulative value over the specified window, or ``None`` if
        the entity does not exist.
    """
    return compute_average_cumulative(entity_name, start_year, end_year)


# ---------------------------------------------------------------------------
# helper to assemble the ToolCallingAgent wired with all wrappers
# ---------------------------------------------------------------------------

def _build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    tool_objects = [
        list_all_entities_tool,
        list_entities_by_category_tool,
        resolve_entity_id_tool,
        get_fiscal_year_end_tool,
        get_cumulative_value_by_id_tool,
        calculate_return_percentage_tool,
        calculate_outperformance_tool,
        compute_average_cumulative_tool,  # noise / distractor
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    agent = ToolCallingAgent(
        tools=tool_objects,
        model=model,
        max_steps=12,          # ample for the intended reasoning path
        verbosity_level=0,     # silence stdout; full trace captured separately
        return_full_result=True,
    )
    return agent


# ---------------------------------------------------------------------------
# CLI entry-point compliant with evaluation harness requirements
# ---------------------------------------------------------------------------

def main() -> None:  # noqa: D401 – simple wrapper
    parser = argparse.ArgumentParser(description="Run the financial QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat model identifier")
    parser.add_argument("--api_key", default=None, help="API key for the model provider")
    parser.add_argument("--api_base", default=None, help="Custom API base URL (optional)")
    parser.add_argument("--output", required=True, help="File where the agent's final answer will be written")
    parser.add_argument("--output_verbose", required=True, help="JSON file with reasoning & tool-call history")
    args = parser.parse_args()

    # 1️⃣  Load system prompt
    system_prompt = Path(args.system_prompt_file).read_text(encoding="utf-8")

    # 2️⃣  Build and execute the agent
    agent = _build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    result = agent.run(system_prompt)
    final_answer = result.output.strip()

    # 3️⃣  Persist the plain answer
    Path(args.output).write_text(final_answer, encoding="utf-8")

    # 4️⃣  Persist the verbose trace
    serialisable_messages = [str(m) for m in result.messages]
    verbose_payload = {
        "output": final_answer,
        "messages": serialisable_messages,
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
