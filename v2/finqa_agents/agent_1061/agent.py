import argparse
import json
from pathlib import Path
from typing import Optional, List

# ---------------------------------------------------------------------------
# Domain-specific helpers we want to expose as *tools*
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_available_segments,
    resolve_segment_alias,
    list_available_metrics,
    get_financial_metric,
    calculate_percentage_change,
    get_random_metric_value,
)

# ---------------------------------------------------------------------------
# Optional dependency: smolagents ------------------------------------------------
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _make_tool
except ImportError:  # pragma: no cover – allow offline stub execution
    ToolCallingAgent = None  # type: ignore
    OpenAIModel = None  # type: ignore
    _make_tool = None  # type: ignore

# ---------------------------------------------------------------------------
# Build smolagents-compatible wrappers around our helper functions
# ---------------------------------------------------------------------------

def _build_tool_wrappers():
    """Return a list of decorator-wrapped tool functions for smolagents.

    If *smolagents* is absent we simply return an empty list – the caller can
    still fall back to the deterministic *stub* execution path.  Every wrapper
    carries an explicit *return type annotation* because smolagents relies on
    them when parsing the function signature.
    """

    if _make_tool is None:
        return []

    @_make_tool
    def list_available_segments_tool() -> List[str]:
        """Return the canonical list of business segment names."""
        return list_available_segments()

    @_make_tool
    def resolve_segment_alias_tool(alias: str) -> Optional[str]:
        """Resolve a human alias (e.g. "tps") into the canonical segment name.

        Args:
            alias: Possible alias for a business segment.
        Returns:
            Canonical segment name if the alias exists, otherwise ``None``.
        """
        return resolve_segment_alias(alias)

    @_make_tool
    def list_available_metrics_tool() -> List[str]:
        """Return the list of all metric names stored in the database."""
        return list_available_metrics()

    @_make_tool
    def get_financial_metric_tool(segment: str, metric: str, year: int) -> Optional[float]:
        """Fetch a numeric metric for a specific segment & year.

        Args:
            segment: Canonical segment name (e.g. "transaction_processing_services").
            metric:  Metric name (e.g. "operating_income").
            year:    Fiscal year (e.g. 2006).
        Returns:
            Numeric value if found, otherwise ``None``.
        """
        return get_financial_metric(segment, metric, year)

    @_make_tool
    def calculate_percentage_change_tool(new_value: float, old_value: float, digits: int = 0) -> str:
        """Compute and format the percentage change between two numbers.

        Args:
            new_value: The newer / more recent value.
            old_value: The older / baseline value.
            digits:    Decimal precision to round to (default: 0).
        Returns:
            Formatted percentage string such as "145%".
        """
        return calculate_percentage_change(new_value, old_value, digits)

    @_make_tool
    def get_random_metric_value_tool(year: int) -> tuple:
        """Return a random (segment, metric, value) triple for a supplied year.

        Args:
            year: Fiscal year of interest.
        Returns:
            Tuple ``(segment_name, metric_name, value)`` picked at random.
        """
        return get_random_metric_value(year)

    return [
        list_available_segments_tool,
        resolve_segment_alias_tool,
        list_available_metrics_tool,
        get_financial_metric_tool,
        calculate_percentage_change_tool,
        get_random_metric_value_tool,
    ]

# ---------------------------------------------------------------------------
# Offline fallback: deterministic stub model
# ---------------------------------------------------------------------------

STUB_MODEL_NAME = "stub"


def _run_stub_agent() -> str:
    """Hard-coded optimal solution used when --model_name stub."""
    # 1️⃣  Resolve alias "tps"
    segment = resolve_segment_alias("tps")
    if not segment:
        raise RuntimeError("Unable to resolve segment alias 'tps'.")

    # 2️⃣  Retrieve operating income for the two years
    op_2006 = get_financial_metric(segment, "operating_income", 2006)
    op_2005 = get_financial_metric(segment, "operating_income", 2005)
    if op_2006 is None or op_2005 is None:
        raise RuntimeError("Operating income data missing from DB.")

    # 3️⃣  Compute percentage change
    return calculate_percentage_change(op_2006, op_2005, digits=0)

# ---------------------------------------------------------------------------
# Build an LLM-backed ToolCallingAgent when smolagents is available
# ---------------------------------------------------------------------------

def _build_llm_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]):
    if ToolCallingAgent is None:
        raise RuntimeError(
            "smolagents is required for real (non-stub) execution but is not installed."
        )

    tools = _build_tool_wrappers()
    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)
    return ToolCallingAgent(
        tools=tools,
        model=model,
        max_steps=10,
        verbosity_level=20,
        return_full_result=True,
    )

# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------

def main():  # noqa: D401
    """Run the agent (stub or real LLM) and save outputs as requested."""
    parser = argparse.ArgumentParser(description="Run the financial QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file")
    parser.add_argument("--output", required=True, help="File where the agent's final answer will be written")
    parser.add_argument("--output_verbose", required=True, help="JSON file with reasoning/tool-call history")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat model name or 'stub'")
    parser.add_argument("--api_key", default=None, help="OpenAI API key (if needed)")
    parser.add_argument("--api_base", default=None, help="OpenAI API base URL (if needed)")
    args = parser.parse_args()

    system_prompt = Path(args.system_prompt_file).read_text()

    # ------------------------------------------------------------------
    # Execute either stub or real agent
    # ------------------------------------------------------------------
    if args.model_name.strip().lower() == STUB_MODEL_NAME:
        final_answer = _run_stub_agent()
        verbose_trace = {
            "mode": "stub",
            "steps": [
                "resolved alias 'tps'",
                "fetched operating_income for 2006 & 2005",
                "calculated percentage change",
            ],
        }
    else:
        agent = _build_llm_agent(args.model_name, args.api_key, args.api_base)
        agent_result = agent.run(system_prompt)
        final_answer = agent_result.output.strip()
        verbose_trace = {
            "mode": "llm",
            "messages": [m.dict() if hasattr(m, "dict") else str(m) for m in agent_result.messages],
        }

    # ------------------------------------------------------------------
    # Persist outputs
    # ------------------------------------------------------------------
    Path(args.output).write_text(final_answer)
    Path(args.output_verbose).write_text(json.dumps(verbose_trace, indent=2))


if __name__ == "__main__":
    main()
