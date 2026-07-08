import argparse
import json
from pathlib import Path
from typing import Any, Dict, List, Optional

# ---------------------------------------------------------------------------
# 1. Ensure the augmented **synthetic_finance.db** exists before importing any
#    tool that depends on it.  If the DB is missing (or an old/minimal version
#    is present) we re-create it on-the-fly.
# ---------------------------------------------------------------------------
from pathlib import Path as _P  # local alias to avoid name clash
from synthetic_db_generator_augmented import create_database  # noqa: E402

_DB_FILE = _P("synthetic_finance.db")
if not _DB_FILE.exists():
    create_database(_DB_FILE)
else:
    # Quick sanity-check – does the `segment_metrics` table exist?  If not we
    # rebuild the DB so the downstream tools can rely on the rich schema.
    import sqlite3

    with sqlite3.connect(_DB_FILE) as _conn:
        cur = _conn.cursor()
        cur.execute(
            """
            SELECT name FROM sqlite_master
            WHERE type = 'table' AND name = 'segment_metrics'
            """
        )
        if cur.fetchone() is None:
            _DB_FILE.unlink()
            create_database(_DB_FILE)

# ---------------------------------------------------------------------------
# 2. Third-party dependency – smolagents
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _make_tool
except ImportError as exc:  # pragma: no cover – evaluation infra installs it
    raise ImportError(
        "The 'smolagents' package is required to run the agent. Install it with\n"
        "    pip install smolagents\n"
    ) from exc

# ---------------------------------------------------------------------------
# 3. Domain-specific tool functions (augmented toolkit)
# ---------------------------------------------------------------------------
from tools_augmented import (  # noqa: E402  – imported after DB is ensured
    list_business_segments,
    list_available_metrics,
    list_years_for_segment_metric,
    get_metric_value_for_segment_year,
    compute_average,
    round_to_int,
    # distraction helpers
    get_metric_value_for_segment_quarter,
    list_segments_with_backlog_above,
)

# ---------------------------------------------------------------------------
# 4. Wrap raw Python callables as *smolagents* tools.  Each docstring fully
#    specifies the arguments so that smolagents can auto-generate JSON schemas.
# ---------------------------------------------------------------------------


@_make_tool
def list_business_segments_tool() -> List[str]:
    """Return the names of every business segment present in the database.

    Returns:
        List[str]: Alphabetically-sorted segment names (e.g. ["Aeronautics", "Space Systems" …]).
    """

    return list_business_segments()


@_make_tool
def list_available_metrics_tool() -> List[str]:
    """Return all metric identifiers that can be queried (e.g., ``"net_sales"``).

    Returns:
        List[str]: Metric identifiers.
    """

    return list_available_metrics()


@_make_tool
def list_years_for_segment_metric_tool(segment_name: str, metric_name: str) -> List[int]:
    """List calendar years that have *annual* data for `metric_name` of `segment_name`.

    Args:
        segment_name (str): Business-segment name (e.g. "Space Systems").
        metric_name (str): Metric identifier (e.g. "net_sales").
    Returns:
        List[int]: Sorted list of calendar years with data.
    """

    return list_years_for_segment_metric(segment_name, metric_name)


@_make_tool
def get_metric_value_for_segment_year_tool(
    segment_name: str, calendar_year: int, metric_name: str
) -> float:
    """Return the *annual* value for a given segment / year / metric.

    Args:
        segment_name (str): Business-segment name.
        calendar_year (int): Calendar year (e.g. 2013).
        metric_name (str): Metric identifier.
    Returns:
        float: Metric value (units depend on the metric; ``net_sales`` is in millions).
    """

    return get_metric_value_for_segment_year(segment_name, calendar_year, metric_name)


@_make_tool
def compute_average_tool(numbers: List[float]) -> float:
    """Arithmetic mean of the supplied list.

    Args:
        numbers (List[float]): Non-empty list of numeric values.
    Returns:
        float: Arithmetic mean.
    """

    return compute_average(numbers)


@_make_tool
def round_to_int_tool(value: float) -> int:
    """Round `value` to the nearest integer using conventional rules.

    Args:
        value (float): Number to round.
    Returns:
        int: Rounded integer.
    """

    return round_to_int(value)


# ------------------------ Distraction helpers ------------------------------


@_make_tool
def get_metric_value_for_segment_quarter_tool(
    segment_name: str, calendar_year: int, quarter: int, metric_name: str
) -> float:
    """Quarter-level metric value (mostly a decoy).

    Args:
        segment_name (str): Business-segment name.
        calendar_year (int): Calendar year.
        quarter (int): Quarter number (1-4).
        metric_name (str): Metric identifier.
    Returns:
        float: Metric value for the specified quarter.
    """

    return get_metric_value_for_segment_quarter(segment_name, calendar_year, quarter, metric_name)


@_make_tool
def list_segments_with_backlog_above_tool(threshold: float, calendar_year: int) -> List[str]:
    """Return segment names whose backlog exceeds `threshold` for `calendar_year`.

    Args:
        threshold (float): Threshold (millions).
        calendar_year (int): Calendar year to inspect.
    Returns:
        List[str]: Segment names meeting the criterion.
    """

    return list_segments_with_backlog_above(threshold, calendar_year)


# All tool objects to be passed into the agent
TOOLS = [
    list_business_segments_tool,
    list_available_metrics_tool,
    list_years_for_segment_metric_tool,
    get_metric_value_for_segment_year_tool,
    compute_average_tool,
    round_to_int_tool,
    # distractions
    get_metric_value_for_segment_quarter_tool,
    list_segments_with_backlog_above_tool,
]

# ---------------------------------------------------------------------------
# 5. Helper to build the ToolCallingAgent
# ---------------------------------------------------------------------------

def build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Instantiate a ToolCallingAgent wired to our financial toolset."""

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)
    agent = ToolCallingAgent(
        tools=TOOLS,
        model=model,
        max_steps=10,
        verbosity_level=1,
        return_full_result=True,
    )
    return agent

# ---------------------------------------------------------------------------
# 6. JSON-serialisation helper – we stringify anything that the stdlib encoder
#    cannot handle to avoid `TypeError: object is not JSON serialisable`.
# ---------------------------------------------------------------------------

def _safe_json(obj: Any) -> Any:
    """Best-effort conversion of *obj* so that it can be fed to ``json.dumps``.

    1. Primitive JSON types are returned unchanged.
    2. Anything that supports ``dict()``/``__dict__`` is converted to that.
    3. Fallback – ``str(obj)``.  This guarantees serialisability.
    """

    if obj is None or isinstance(obj, (int, float, str, bool)):
        return obj
    if isinstance(obj, (list, tuple)):
        return [_safe_json(i) for i in obj]
    if isinstance(obj, dict):
        return {k: _safe_json(v) for k, v in obj.items()}
    if hasattr(obj, "__dict__"):
        return {k: _safe_json(v) for k, v in obj.__dict__.items()}
    # Fallback – string representation
    return str(obj)


# ---------------------------------------------------------------------------
# 7. CLI entry-point
# ---------------------------------------------------------------------------

def main() -> None:
    """Execute the LLM agent and save both the answer and a verbose trace."""

    parser = argparse.ArgumentParser(description="Run the financial QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="LLM model identifier")
    parser.add_argument("--api_key", default=None, help="OpenAI-compatible API key")
    parser.add_argument("--api_base", default=None, help="Alternative API base URL (if any)")
    parser.add_argument("--output", required=True, help="File where the final answer is written")
    parser.add_argument(
        "--output_verbose",
        required=True,
        help="JSON file capturing the agent's reasoning & tool calls",
    )
    args = parser.parse_args()

    # 1️⃣  Read system prompt
    system_prompt = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build & run the agent
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    run_result = agent.run(system_prompt)

    # 3️⃣  Persist the short answer
    Path(args.output).write_text(run_result.output.strip())

    # 4️⃣  Persist a JSON-serialisable verbose trace
    serialised: Dict[str, Any] = {
        "answer": run_result.output,
        "messages": _safe_json(run_result.messages),
    }
    Path(args.output_verbose).write_text(json.dumps(serialised, indent=2))


if __name__ == "__main__":
    main()
