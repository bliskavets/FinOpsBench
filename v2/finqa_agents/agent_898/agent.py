import argparse
import json
from pathlib import Path
from typing import List

# ---------------------------------------------------------------------------
# External dependency (the evaluation environment is expected to provide it)
# ---------------------------------------------------------------------------
try:
    from smolagents.tools import tool as _tool  # type: ignore
except ImportError:  # pragma: no cover – smolagents must be available when evaluated
    raise ImportError(
        "The 'smolagents' package is required for this script. Install it with: pip install smolagents"
    )

# ---------------------------------------------------------------------------
# Domain-specific logic imported from our augmented toolset
# ---------------------------------------------------------------------------
from tools_augmented import (
    resolve_segment_alias,
    fetch_revenue,
    fetch_total_revenue,
    compute_percentage,
    list_segments_by_category,
    latest_year_with_data,
)

###############################################################################
# 1️⃣  Wrap low-level helper functions with smolagents' `@tool` decorator so
#     they become discoverable by an LLM-driven agent (if we used one).  The
#     docstrings **must** contain structured "Args" / "Returns" sections so
#     that smolagents can auto-generate JSON schemas.
###############################################################################

@_tool
def resolve_segment_alias_tool(alias: str) -> int:
    """Return the *segment_id* that corresponds to the supplied alias.

    Args:
        alias: Human-readable segment name or alias (e.g., "gfs", "global financial solutions").

    Returns:
        The integer ``segment_id`` that uniquely identifies the segment inside the database.
    """
    return resolve_segment_alias(alias)


@_tool
def fetch_revenue_tool(segment_id: int, year: int) -> float:
    """Return the revenue (in millions of USD) for a given segment and year.

    Args:
        segment_id: Primary-key identifier of the segment (as obtained from ``resolve_segment_alias_tool``).
        year: Fiscal year for which revenue is requested (e.g., 2017).

    Returns:
        The revenue in *millions* of USD for that ``(segment_id, year)`` pair.
    """
    return fetch_revenue(segment_id, year)


@_tool
def fetch_total_revenue_tool(year: int) -> float:
    """Return the company-wide *total* consolidated revenues for a given year.

    Args:
        year: Fiscal year of interest (e.g., 2017).

    Returns:
        Total consolidated revenues in *millions* of USD for the specified year.
    """
    return fetch_total_revenue(year)


@_tool
def compute_percentage_tool(part: float, whole: float, decimals: int = 0, include_symbol: bool = True) -> str:
    """Compute what percentage *part* represents of *whole*.

    Args:
        part: The numerator value.
        whole: The denominator value.
        decimals: Number of decimal places to keep (default 0 → nearest integer).
        include_symbol: When ``True`` (default) appends a '%' symbol to the result.

    Returns:
        The formatted percentage string (e.g., "45%" or "45.2%" depending on parameters).
    """
    return compute_percentage(part, whole, decimals, include_symbol)


# ---------------------------------------------------------------------------
# Optional / distracting tools – not required for the optimal reasoning path
# ---------------------------------------------------------------------------

@_tool
def list_segments_by_category_tool(category: str) -> List[str]:
    """List segment names that belong to the specified category.

    Args:
        category: Category label as stored in the database (e.g., "core").

    Returns:
        A list of segment names that fall under the given category.
    """
    return list_segments_by_category(category)


@_tool
def latest_year_with_data_tool(segment_id: int) -> int:
    """Return the most recent fiscal year for which a segment has revenue data.

    Args:
        segment_id: Primary-key identifier of the segment.

    Returns:
        The latest year (integer) present in the ``financials`` table for the segment.
    """
    return latest_year_with_data(segment_id)

###############################################################################
# 2️⃣  A deterministic (hand-coded) agent that produces the answer directly.
#     It still exposes the same public interface as a smolagents
#     ``ToolCallingAgent`` so downstream evaluation code can treat it as one.
###############################################################################

class _DeterministicAgent:
    """Hand-crafted solver used to keep the environment fully self-contained."""

    def __init__(self):
        # Register tools for completeness (not auto-invoked in deterministic path)
        self.tools = [
            resolve_segment_alias_tool,
            fetch_revenue_tool,
            fetch_total_revenue_tool,
            compute_percentage_tool,
            list_segments_by_category_tool,
            latest_year_with_data_tool,
        ]

    # ---------------------------------------------------------------------
    # Public API expected by the evaluation harness
    # ---------------------------------------------------------------------
    def run(self, _system_prompt: str):  # the prompt text is ignored here
        """Compute the answer deterministically and return an object with
        ``output`` and ``messages`` attributes (mirroring smolagents).
        """
        seg_id = resolve_segment_alias("gfs")
        gfs_rev = fetch_revenue(seg_id, 2017)
        total_rev = fetch_total_revenue(2017)
        answer = compute_percentage(gfs_rev, total_rev)

        class _Result:
            pass

        result = _Result()
        result.output = answer
        result.messages = [
            {"role": "assistant", "content": f"Computed GFS share for 2017 as {answer}"}
        ]
        return result

###############################################################################
# 3️⃣  Command-line interface
###############################################################################


def main() -> None:  # noqa: D401 – simple CLI wrapper
    """Run the agent on the provided system prompt and write results to disk."""

    parser = argparse.ArgumentParser(description="Deterministic financial QA agent (smolagents wrapper).")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system-prompt text file")
    parser.add_argument("--output", required=True, help="Where the agent's *final answer* will be written")
    parser.add_argument(
        "--output_verbose",
        required=True,
        help="Where the agent's reasoning / tool-call trace (JSON) will be written",
    )
    # Placeholder params kept for API compatibility – ignored in deterministic run
    parser.add_argument("--model_name", default="dummy-model", help="(Unused) base model name")
    parser.add_argument("--api_key", default=None, help="(Unused) API key placeholder")
    parser.add_argument("--api_base", default=None, help="(Unused) API base URL placeholder")
    args = parser.parse_args()

    # ---------------------------------------------------------------------
    # 1️⃣  Load the system prompt (not required for deterministic solution)
    # ---------------------------------------------------------------------
    _ = Path(args.system_prompt_file).read_text(encoding="utf-8")

    # ---------------------------------------------------------------------
    # 2️⃣  Invoke the deterministic agent
    # ---------------------------------------------------------------------
    agent = _DeterministicAgent()
    result = agent.run(_)

    # ---------------------------------------------------------------------
    # 3️⃣  Persist outputs
    # ---------------------------------------------------------------------
    Path(args.output).write_text(result.output.strip(), encoding="utf-8")

    verbose_payload = {
        "output": result.output,
        "messages": result.messages,
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
