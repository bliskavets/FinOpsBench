import argparse
import json
from pathlib import Path
from typing import Optional, List

# ---------------------------------------------------------------------------
# External dependency – the evaluation harness is expected to provide this
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _make_tool
except ImportError as exc:  # pragma: no cover
    raise ImportError(
        "The 'smolagents' package is required to run the agent. Install it via\n"
        "    pip install smolagents\n"
        "before executing this script."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific logic – import the helper functions that actually talk to the
# SQLite DB.  We wrap them below so that each has a richly-described docstring –
# a requirement for smolagents’ automated JSON-schema extraction.
# ---------------------------------------------------------------------------
import tools_augmented as _t

# =============================================================================
# Wrapper helpers (the @tool decorator introspects the docstring)
# =============================================================================


@_make_tool
def get_snapshot_balance_tool(liability_type: str, snapshot_date: str) -> int:  # noqa: D401
    """Return the point-in-time balance (in millions USD).

    Args:
        liability_type: The liability category to query (e.g. ``"exit_cost"`` 
            or ``"pension"``).
        snapshot_date: An ISO date string in the form ``YYYY-MM-DD`` such as
            ``"2014-12-31"``.

    Returns:
        The recorded **balance** for *liability_type* on *snapshot_date* (in
        millions of U.S. dollars).
    """
    return _t.get_snapshot_balance(liability_type, snapshot_date)


@_make_tool
def get_year_end_balance_tool(liability_type: str, fiscal_year: int) -> int:  # noqa: D401
    """Return the year-end (31-Dec) balance for the given fiscal year.

    Args:
        liability_type: The liability category, e.g. ``"exit_cost"``.
        fiscal_year: Four-digit fiscal year such as ``2014``.

    Returns:
        Balance in millions USD as of 31-Dec for *fiscal_year*.
    """
    return _t.get_year_end_balance(liability_type, fiscal_year)


@_make_tool
def list_snapshots_for_year_tool(liability_type: str, fiscal_year: int) -> List[tuple]:  # noqa: D401
    """List all snapshot (date, balance) pairs within the specified year.

    Args:
        liability_type: Liability category name.
        fiscal_year: Fiscal year of interest (e.g. ``2014``).

    Returns:
        A list of tuples where the first element is an ISO date string and the
        second element is the balance (millions USD).
    """
    return _t.list_snapshots_for_year(liability_type, fiscal_year)


@_make_tool
def get_total_movements_tool(liability_type: str, fiscal_year: int) -> int:  # noqa: D401
    """Return the net movements (charges, cash, etc.) for one fiscal year.

    Args:
        liability_type: Liability category to query.
        fiscal_year: Four-digit fiscal year.

    Returns:
        Signed integer representing the sum of all movement amounts recorded
        for *liability_type* in *fiscal_year* (millions USD).
    """
    return _t.get_total_movements(liability_type, fiscal_year)


@_make_tool
def get_movement_breakdown_tool(liability_type: str, fiscal_year: int) -> List[tuple]:  # noqa: D401
    """Detailed movement breakdown for a liability and year (mainly a decoy).

    Args:
        liability_type: Liability type string.
        fiscal_year: Fiscal year (e.g. ``2014``).

    Returns:
        A list of ``(movement_type, amount)`` tuples.
    """
    return _t.get_movement_breakdown(liability_type, fiscal_year)


@_make_tool
def compute_absolute_difference_tool(a: int, b: int) -> int:  # noqa: D401
    """Return the absolute difference ``|a – b|``.

    Args:
        a: First integer value.
        b: Second integer value.

    Returns:
        The non-negative absolute difference between *a* and *b*.
    """
    return _t.compute_absolute_difference(a, b)


@_make_tool
def compute_absolute_value_tool(x: int) -> int:  # noqa: D401
    """Return the absolute value of *x*.

    Args:
        x: Integer input.

    Returns:
        ``abs(x)``.
    """
    return _t.compute_absolute_value(x)


@_make_tool
def add_numbers_tool(*values: int) -> int:  # noqa: D401
    """Return the arithmetic sum of all provided integers.

    Args:
        values: One or more integer numbers to be summed.  Because the function
            signature uses the ``*values`` *var-positional* notation, callers
            can supply any number of individual integers (e.g., ``1, 2, 3``) or
            expand an existing sequence with the ``*`` operator.

    Returns:
        The integer sum of all supplied *values*.
    """
    # ``values`` arrives as a tuple – pass it straight to the underlying helper
    return _t.add_numbers(*values)


@_make_tool
def list_liability_types_tool() -> List[str]:  # noqa: D401
    """Return a list of all liability types present in the database.

    Returns:
        A list of distinct liability-type strings (e.g., ``["exit_cost", "pension"]``).
    """
    return _t.list_liability_types()


# ---------------------------------------------------------------------------
# Aggregate the wrapped tool objects into a list that the agent will consume
# ---------------------------------------------------------------------------
_TOOL_OBJECTS = [
    get_snapshot_balance_tool,
    get_year_end_balance_tool,
    list_snapshots_for_year_tool,
    get_total_movements_tool,
    get_movement_breakdown_tool,
    compute_absolute_difference_tool,
    compute_absolute_value_tool,
    add_numbers_tool,
    list_liability_types_tool,
]


# =============================================================================
# Helper to construct the ToolCallingAgent
# =============================================================================

def _build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Create and configure a ToolCallingAgent wired to our wrapped tools."""

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    agent = ToolCallingAgent(
        tools=_TOOL_OBJECTS,
        model=model,
        max_steps=10,
        verbosity_level=1,
        return_full_result=True,
    )
    return agent


# =============================================================================
# CLI entry-point
# =============================================================================

def main() -> None:  # noqa: D401
    """Execute the LLM-powered agent and persist its answer & reasoning."""

    parser = argparse.ArgumentParser(description="Run the financial QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file")
    parser.add_argument("--output", required=True, help="File where the agent's final answer will be written")
    parser.add_argument("--output_verbose", required=True, help="JSON file with the agent's full reasoning trace")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat model name")
    parser.add_argument("--api_key", default=None, help="Model API key (optional)")
    parser.add_argument("--api_base", default=None, help="Custom API base URL (optional)")
    args = parser.parse_args()

    # 1️⃣  Load the system prompt text
    system_prompt = Path(args.system_prompt_file).read_text(encoding="utf-8")

    # 2️⃣  Build and run the agent
    agent = _build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    agent_result = agent.run(system_prompt)

    final_answer: str = str(agent_result.output).strip()

    # 3️⃣  Persist outputs
    Path(args.output).write_text(final_answer, encoding="utf-8")

    verbose_payload = {
        "answer": final_answer,
        "messages": [m.model_dump() if hasattr(m, "model_dump") else str(m) for m in agent_result.messages],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
