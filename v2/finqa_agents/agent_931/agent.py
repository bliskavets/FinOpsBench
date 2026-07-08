import argparse
import json
from pathlib import Path
from typing import List, Dict, Tuple, Optional

"""
Fixed version of agent.py
• Removes spurious duplicate/irrelevant code block that imported non-existent tools.
• Adds explicit return-type annotations to every @tool-decorated wrapper so that
  smolagents can derive the JSON schema (the previous crash happened because
  top_categories_by_revenue_tool and aggregate_segment_revenue_tool had no
  return type hint).
The behavioural logic is unchanged: the agent still supports a cheap "mock"
mode (no LLM call, ground-truth answer via correct_plan_augmented.py) and a
real mode that relies on smolagents + OpenAI-compatible models.
"""

###############################################################################
# MOCK-MODE helper                                                             #
###############################################################################

def _run_mock_mode(output_file: Path) -> None:
    """Bypass the LLM and emit the ground-truth answer (for fast CI runs)."""
    from correct_plan_augmented import compute_answer  # local import

    output_file.write_text(compute_answer().strip())


###############################################################################
# REAL-MODE helpers (requires *smolagents*)                                    #
###############################################################################


def _build_smolagents_agent(
    model_name: str,
    api_key: Optional[str],
    api_base: Optional[str],
):
    """Return a ToolCallingAgent wired to the finance-domain tools."""

    try:
        from smolagents import ToolCallingAgent
        from smolagents.models import OpenAIModel
        from smolagents.tools import tool as _make_tool
    except ImportError as exc:  # pragma: no cover
        raise ImportError(
            "smolagents is required for real-mode. Install with `pip install smolagents`."
        ) from exc

    # ------------------------------------------------------------------
    # Import domain-specific primitives (talk to SQLite DB via wrappers)
    # ------------------------------------------------------------------
    from tools_augmented import (
        list_revenue_segments,
        list_categories_for_segment,
        list_years_with_data,
        get_category_revenue,
        compute_mean,
        top_categories_by_revenue,
        aggregate_segment_revenue,
    )

    # ------------------------- tool wrappers --------------------------

    @_make_tool
    def list_revenue_segments_tool() -> List[str]:
        """Return the names of all business segments."""
        return list_revenue_segments()

    @_make_tool
    def list_categories_for_segment_tool(segment: str) -> List[str]:
        """List revenue categories that belong to *segment*.

        Args:
            segment: Business segment name (e.g. "investing & lending").
        Returns:
            Alphabetically-sorted category names.
        """
        return list_categories_for_segment(segment)

    @_make_tool
    def list_years_with_data_tool(segment: str, category: str) -> List[int]:
        """Years for which (segment, category) has revenue data.

        Args:
            segment: Segment name.
            category: Category inside the segment.
        Returns:
            Sorted list of integer years.
        """
        return list_years_with_data(segment, category)

    @_make_tool
    def get_category_revenue_tool(segment: str, category: str, year: int) -> float:
        """Fetch revenue (in millions) for (segment, category, year).

        Args:
            segment: Segment name.
            category: Category name.
            year: Fiscal year.
        Returns:
            Revenue expressed in millions USD.
        """
        return get_category_revenue(segment, category, year)

    @_make_tool
    def compute_mean_tool(values: List[float]) -> float:
        """Arithmetic average of *values*.

        Args:
            values: List of numeric values.
        Returns:
            Mean of the list.
        """
        return compute_mean(values)

    # ----------- optional / exploratory helpers (decoys) --------------

    @_make_tool
    def top_categories_by_revenue_tool(year: int, top_n: int = 3) -> List[Tuple[str, str, float]]:
        """Return the *top_n* highest-revenue categories for *year*.

        Args:
            year: Fiscal year of interest.
            top_n: Number of entries to return.
        Returns:
            List of (segment, category, revenue_millions) tuples.
        """
        return top_categories_by_revenue(year, top_n)

    @_make_tool
    def aggregate_segment_revenue_tool(year: int) -> Dict[str, float]:
        """Aggregate total revenue by segment for *year*.

        Args:
            year: Fiscal year.
        Returns:
            Mapping segment → total revenue (millions).
        """
        return aggregate_segment_revenue(year)

    tools = [
        list_revenue_segments_tool,
        list_categories_for_segment_tool,
        list_years_with_data_tool,
        get_category_revenue_tool,
        compute_mean_tool,
        top_categories_by_revenue_tool,
        aggregate_segment_revenue_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tools,
        model=model,
        max_steps=12,
        verbosity_level=0,
        return_full_result=True,
    )


def _run_real_mode(
    system_prompt: str,
    output_file: Path,
    verbose_file: Path,
    model_name: str,
    api_key: Optional[str],
    api_base: Optional[str],
) -> None:
    """Execute the LLM-powered agent and capture output + trace."""

    agent = _build_smolagents_agent(model_name, api_key, api_base)
    result = agent.run(system_prompt)

    answer = str(result.output).strip()
    verbose_json = {
        "output": answer,
        "messages": [
            (m.to_dict() if hasattr(m, "to_dict") else str(m))  # type: ignore[attr-defined]
            for m in result.messages
        ],
    }

    output_file.write_text(answer)
    verbose_file.write_text(json.dumps(verbose_json, indent=2))


###############################################################################
# CLI entry-point                                                              #
###############################################################################

def main() -> None:  # pragma: no cover
    parser = argparse.ArgumentParser(description="Run the Investing & Lending QA agent")
    parser.add_argument("--system_prompt_file", required=True, help="Path to system_prompt.txt")
    parser.add_argument("--output", required=True, help="File where the agent's answer will be written")
    parser.add_argument(
        "--output_verbose",
        required=True,
        help="JSON file capturing the agent's reasoning & tool-call history",
    )
    parser.add_argument("--model_name", default="mock", help="Chat-model name or 'mock'")
    parser.add_argument("--api_key", default=None, help="API key for the model (if needed)")
    parser.add_argument("--api_base", default=None, help="Alternate API base URL")
    args = parser.parse_args()

    system_prompt = Path(args.system_prompt_file).read_text()
    output_path = Path(args.output)
    verbose_path = Path(args.output_verbose)

    if args.model_name.lower() == "mock":
        _run_mock_mode(output_path)
        verbose_path.write_text(json.dumps({"mode": "mock", "info": "Answer computed locally"}))
    else:
        _run_real_mode(
            system_prompt,
            output_path,
            verbose_path,
            args.model_name,
            args.api_key,
            args.api_base,
        )


if __name__ == "__main__":
    main()
