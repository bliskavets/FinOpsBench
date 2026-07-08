import argparse
import json
from pathlib import Path
from typing import Any, List, Optional

# ---------------------------------------------------------------------------
# Third-party dependency: smolagents
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _make_tool
except ImportError as exc:  # pragma: no cover
    raise ImportError(
        "The 'smolagents' package is required to run this agent. "
        "Install it with `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific helper functions (augmented tool layer)
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_all_fiscal_years,
    list_available_metrics,
    get_year_id,
    get_metric_id,
    fetch_metric_value,
    compute_average,
    # Decoy helpers – not necessary for the optimal path, but exposed anyway
    get_interest_income,
    get_tax_rate_adjustment_note,
)

###############################################################################
# Wrap every helper in a *smolagents* Tool with a well-formed docstring       #
###############################################################################


@_make_tool
def list_all_fiscal_years_tool() -> List[int]:
    """Return every fiscal year stored in the synthetic finance database."""

    return list_all_fiscal_years()


@_make_tool
def list_available_metrics_tool() -> List[str]:
    """Return the names of all metrics present in the database."""

    return list_available_metrics()


@_make_tool
def get_year_id_tool(year: int) -> int:
    """Translate a *calendar* year into the internal row-ID used by the DB.

    Args:
        year: Fiscal/calendar year, e.g. ``2010``.

    Returns:
        Integer primary-key ID from the ``fiscal_years`` table.
    """

    return get_year_id(year)


@_make_tool
def get_metric_id_tool(metric_name: str) -> int:
    """Retrieve the internal ID associated with a metric name.

    Args:
        metric_name: Exact name of the metric (case-sensitive),
            e.g. ``"effective_tax_rate"``.

    Returns:
        Integer primary-key ID from the ``metrics`` table.
    """

    return get_metric_id(metric_name)


@_make_tool
def fetch_metric_value_tool(year_id: int, metric_id: int) -> float:
    """Fetch the numeric value for a (year_id, metric_id) combination.

    Args:
        year_id: Primary-key ID of the fiscal year (see ``get_year_id_tool``).
        metric_id: Primary-key ID of the metric (see ``get_metric_id_tool``).

    Returns:
        The stored numeric value (``float``).
    """

    return fetch_metric_value(year_id, metric_id)


@_make_tool
def compute_average_tool(values: List[float]) -> float:
    """Compute the arithmetic mean of *values* rounded to one decimal place.

    Args:
        values: List of numeric values to average.

    Returns:
        Mean of the supplied values rounded to one decimal place.
    """

    return compute_average(values)

###############################################################################
# Distraction tools – they do NOT contribute to the shortest correct path.   #
###############################################################################


@_make_tool
def get_interest_income_tool(year: int) -> float:
    """Return the (random) interest-income figure for the specified year.

    Args:
        year: Fiscal/calendar year of interest.

    Returns:
        Interest income in USD millions (randomly generated – **decoy**).
    """

    return get_interest_income(year)


@_make_tool
def get_tax_rate_adjustment_note_tool(year: int) -> str:
    """Return any adjustment note related to the effective tax rate.

    Args:
        year: Fiscal/calendar year.

    Returns:
        Human-readable note string (always a placeholder – **decoy**).
    """

    return get_tax_rate_adjustment_note(year)


# ---------------------------------------------------------------------------
# Helper to construct the ToolCallingAgent wired to the full toolset
# ---------------------------------------------------------------------------

def build_agent(
    model_name: str = "gpt-3.5-turbo-0613",
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> ToolCallingAgent:
    """Create an agent instance with every tool registered."""

    tool_objects = [
        list_all_fiscal_years_tool,
        list_available_metrics_tool,
        get_year_id_tool,
        get_metric_id_tool,
        fetch_metric_value_tool,
        compute_average_tool,
        # Decoys
        get_interest_income_tool,
        get_tax_rate_adjustment_note_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    agent = ToolCallingAgent(
        tools=tool_objects,
        model=model,
        max_steps=15,
        return_full_result=True,
        verbosity_level=20,
    )
    return agent


# ---------------------------------------------------------------------------
# JSON-serialisation helper so that complex objects can be dumped to disk
# ---------------------------------------------------------------------------

def _serialise(obj: Any) -> Any:  # noqa: D401 – helper, not public API
    """Best-effort conversion so that ``json.dumps`` never fails."""

    # pydantic-based objects implement ``model_dump``
    if hasattr(obj, "model_dump"):
        return obj.model_dump(exclude_none=True)

    # Primitive types – return as-is
    if isinstance(obj, (str, int, float, bool, type(None))):
        return obj

    # Containers – recurse
    if isinstance(obj, dict):
        return {k: _serialise(v) for k, v in obj.items()}
    if isinstance(obj, (list, tuple)):
        return [_serialise(i) for i in obj]

    # Fallback: string representation
    return str(obj)


# ---------------------------------------------------------------------------
# CLI entry-point expected by the evaluation harness
# ---------------------------------------------------------------------------

def main() -> None:  # noqa: D401
    """Run the agent on the provided system prompt and persist its outputs."""

    parser = argparse.ArgumentParser(description="Run the finance-QA LLM agent.")
    parser.add_argument(
        "--system_prompt_file", required=True, help="Path to the system prompt text file"
    )
    parser.add_argument(
        "--output", required=True, help="File where the agent's final answer will be written"
    )
    parser.add_argument(
        "--output_verbose",
        required=True,
        help="JSON file capturing the agent's reasoning & tool-call history",
    )
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613")
    parser.add_argument("--api_key", default=None)
    parser.add_argument("--api_base", default=None)
    args = parser.parse_args()

    # 1️⃣  Read system prompt ------------------------------------------------
    system_prompt = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build and run the agent ------------------------------------------
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    result = agent.run(system_prompt)

    # 3️⃣  Persist results ---------------------------------------------------
    Path(args.output).write_text(result.output.strip())

    verbose_payload = {
        "output": result.output,
        "messages": [_serialise(m) for m in result.messages],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2, default=str))


if __name__ == "__main__":
    main()