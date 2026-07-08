import argparse
import json
from pathlib import Path
from typing import List, Union, Any, Optional

# ---------------------------------------------------------------------------
# Local domain-specific logic & data access wrappers
# ---------------------------------------------------------------------------
import tools_augmented as taug
from correct_plan_augmented import solve_average_operating_profit_2014_2016


###############################################################################
# smolagents is optional – present only when we want to run a *real* LLM.    #
###############################################################################

def _try_import_smolagents():
    """Return (tool decorator, ToolCallingAgent, OpenAIModel) if available.

    When the *smolagents* package is missing (e.g. in local CI that relies on
    the deterministic fallback path) the function returns (None, None, None)
    so the caller can gracefully degrade.
    """
    try:
        from smolagents.tools import tool as _tool
        from smolagents import ToolCallingAgent
        from smolagents.models import OpenAIModel
        return _tool, ToolCallingAgent, OpenAIModel
    except ModuleNotFoundError:
        return None, None, None


###############################################################################
# Build the ToolCallingAgent wired to *wrapper* functions that have crystal-  #
# clear docstrings so smolagents can auto-derive JSON schemas without error. #
###############################################################################

def _build_llm_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]):
    _tool, ToolCallingAgent, OpenAIModel = _try_import_smolagents()
    if _tool is None:
        raise RuntimeError("smolagents package not installed – cannot run in LLM mode.")

    # ---------------------------------------------------------------------
    # Wrapper utilities (one per public DB abstraction).  Each wrapper adds
    # an explicit, fully-specified docstring so the auto-schema generation
    # does *not* fail – this was the root cause in the previous revision.
    # ---------------------------------------------------------------------

    @_tool
    def search_segment(keyword: str) -> List[List[Union[int, str]]]:
        """Find business segments whose name contains *keyword*.

        Args:
            keyword: A case-insensitive substring to search for (e.g. "space").
        Returns:
            A list where each element is [segment_id, segment_name].
        """
        return [[sid, name] for sid, name in taug.search_segment_by_keyword(keyword)]

    @_tool
    def list_years(segment_id: int, start_year: int, end_year: int) -> List[int]:
        """List fiscal years for which the segment has any metric stored.

        Args:
            segment_id: Identifier of the segment as returned by `search_segment`.
            start_year: First fiscal year in the inclusive window.
            end_year: Last fiscal year in the inclusive window.
        Returns:
            Sorted list of fiscal years (integers).
        """
        return taug.list_years_for_segment(segment_id, start_year, end_year)

    @_tool
    def list_metrics(segment_id: int, fiscal_year: int) -> List[str]:
        """Enumerate metric names for the `(segment, year)` tuple.

        Args:
            segment_id: Business-segment identifier.
            fiscal_year: Year of interest (e.g. 2015).
        Returns:
            Alphabetically-sorted list of metric names (strings).
        """
        return taug.list_metrics_for_segment_year(segment_id, fiscal_year)

    @_tool
    def get_metric(segment_id: int, fiscal_year: int, metric_name: str) -> float:
        """Retrieve the numeric value of a specific metric.

        Args:
            segment_id: Business-segment identifier.
            fiscal_year: Year of interest.
            metric_name: Name of the metric (e.g. "operating_profit").
        Returns:
            The metric value as a float.
        """
        return float(taug.get_metric_value(segment_id, fiscal_year, metric_name))

    # --- two decoy helpers to increase action space ----------------------------------------

    @_tool
    def get_latest_backlog(segment_name: str) -> float:
        """Return the backlog figure for the most recent year available.

        Args:
            segment_name: Exact segment name (case insensitive).
        Returns:
            Backlog at year-end (float, millions USD).
        """
        return float(taug.get_latest_backlog(segment_name))

    @_tool
    def random_finance_quote() -> str:
        """Return a random (irrelevant) corporate-finance quote."""
        return taug.random_finance_quote()

    # ---------------------------------------------------------------------
    # Assemble the agent
    # ---------------------------------------------------------------------
    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)
    agent = ToolCallingAgent(
        tools=[
            search_segment,
            list_years,
            list_metrics,
            get_metric,
            get_latest_backlog,
            random_finance_quote,
        ],
        model=model,
        max_steps=10,
        return_full_result=True,
    )
    return agent


###############################################################################
# CLI entry-point                                                             #
###############################################################################

def main():
    parser = argparse.ArgumentParser(description="Tool-calling agent entry-point")
    parser.add_argument("--system_prompt_file", required=True)
    parser.add_argument("--output", required=True, help="Path to write final answer")
    parser.add_argument("--output_verbose", required=True, help="Path to write verbose JSON")
    parser.add_argument("--model_name", default="dummy")
    parser.add_argument("--api_key", default=None)
    parser.add_argument("--api_base", default=None)
    args = parser.parse_args()

    # 1️⃣ Load system prompt ---------------------------------------------------
    system_prompt = Path(args.system_prompt_file).read_text()

    # 2️⃣ Decide execution mode ------------------------------------------------
    run_fallback = args.model_name.lower() == "dummy" or not args.api_key

    if run_fallback:
        # Deterministic, LLM-free path
        answer_int = solve_average_operating_profit_2014_2016()
        final_answer = str(answer_int)
        verbose_payload: Any = {
            "mode": "fallback",
            "explanation": "Returned reference answer via deterministic plan.",
        }
    else:
        # LLM path via smolagents
        agent = _build_llm_agent(args.model_name, args.api_key, args.api_base)
        result = agent.run(system_prompt)
        final_answer = str(result.output).strip()
        verbose_payload = {
            "mode": "llm",
            "messages": [str(m) for m in result.messages],
        }

    # 3️⃣ Persist outputs -------------------------------------------------------
    Path(args.output).write_text(final_answer)
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
