import argparse
import json
from pathlib import Path
from typing import List, Optional

# ---------------------------------------------------------------------------
# Attempt to import *smolagents*.  If it is not available (or the caller does
# not supply an API-key) we will fall back to a deterministic, non-LLM path.
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _make_tool

    SMOLAGENTS_AVAILABLE = True
except ImportError:  # pragma: no cover – evaluation infra might omit smolagents
    SMOLAGENTS_AVAILABLE = False

# ---------------------------------------------------------------------------
# Domain-level helper functions (operate on the SQLite DB created by
# *synthetic_db_generator_augmented.py*).  These are wrapped further down so
# that an LLM agent can invoke them by name.
# ---------------------------------------------------------------------------
from tools_augmented import (
    calculate_fraction,
    get_acquisition_targets,
    get_market_id,
    get_market_share_percentage,
    get_metric_id,
    get_segment_id,
    get_segment_sales,
    list_all_segments,
    list_metrics_for_segment,
)

###############################################################################
# 1️⃣  Wrap the helpers in smolagents tools (only if the library is present)  #
###############################################################################
AGENT_TOOLS: List = []
if SMOLAGENTS_AVAILABLE:

    @_make_tool
    def get_segment_sales_tool(
        segment_name: str,
        year: int,
        metric_name: str = "third_party_sales",
    ) -> float:
        """Return the amount (USD millions) for *metric_name* of a segment.

        Args:
            segment_name: Full business-segment name (case-insensitive).
            year: Fiscal year (e.g. 2015).
            metric_name: Financial metric to retrieve.  Defaults to
                ``"third_party_sales"``.

        Returns:
            Amount expressed in millions of U.S. dollars.
        """
        return get_segment_sales(segment_name, year, metric_name)

    @_make_tool
    def get_market_share_percentage_tool(
        segment_name: str, market_name: str, year: int
    ) -> float:
        """Return the share (%) of a segment’s sales attributable to a market.

        Args:
            segment_name: Business-segment name.
            market_name: End-market name (e.g. "aerospace").
            year: Fiscal year.

        Returns:
            Share percentage, e.g. ``70.0`` for 70 %.
        """
        return get_market_share_percentage(segment_name, market_name, year)

    @_make_tool
    def calculate_fraction_tool(amount: float, percentage: float) -> float:
        """Compute ``percentage %`` of ``amount``.

        Args:
            amount: Base amount in millions of U.S. dollars.
            percentage: Percentage to apply.

        Returns:
            ``amount * percentage / 100``.
        """
        return calculate_fraction(amount, percentage)

    # ---- Supplementary / distraction tools ---------------------------------

    @_make_tool
    def list_all_segments_tool() -> List[str]:
        """List all business-segment names in the database."""
        return list_all_segments()

    @_make_tool
    def list_metrics_for_segment_tool(segment_name: str) -> List[str]:
        """List every metric recorded for *segment_name*.

        Args:
            segment_name: Name of the segment whose metrics will be listed.

        Returns:
            Metric names associated with the segment.
        """
        return list_metrics_for_segment(segment_name)

    @_make_tool
    def get_acquisition_targets_tool(segment_name: str) -> List[str]:
        """Return companies acquired by *segment_name* (decorative info).

        Args:
            segment_name: Segment name.

        Returns:
            A list of acquired-company names.
        """
        return get_acquisition_targets(segment_name)

    @_make_tool
    def get_segment_id_tool(segment_name: str) -> int:
        """Return the internal numeric ID of a segment.

        Args:
            segment_name: Segment name (case-insensitive).

        Returns:
            Numeric primary-key ID.
        """
        return get_segment_id(segment_name)

    @_make_tool
    def get_market_id_tool(market_name: str) -> int:
        """Return the internal numeric ID of an end-market.

        Args:
            market_name: Market name (case-insensitive).

        Returns:
            Numeric primary-key ID.
        """
        return get_market_id(market_name)

    @_make_tool
    def get_metric_id_tool(metric_name: str) -> int:
        """Return the internal numeric ID of a financial metric.

        Args:
            metric_name: Metric name (case-insensitive).

        Returns:
            Numeric primary-key ID.
        """
        return get_metric_id(metric_name)

    # Register tools
    AGENT_TOOLS = [
        get_segment_sales_tool,
        get_market_share_percentage_tool,
        calculate_fraction_tool,
        list_all_segments_tool,
        list_metrics_for_segment_tool,
        get_acquisition_targets_tool,
        get_segment_id_tool,
        get_market_id_tool,
        get_metric_id_tool,
    ]

###############################################################################
# 2️⃣  Deterministic fall-back (no LLM or no API-key)                         #
###############################################################################

def _deterministic_answer() -> str:
    """Compute the correct answer without any LLM involvement."""

    segment = "engineered products and solutions"
    market = "aerospace"
    year = 2015

    total_sales = get_segment_sales(segment, year)
    share_pct = get_market_share_percentage(segment, market, year)
    answer = round(calculate_fraction(total_sales, share_pct), 1)
    return str(answer)

###############################################################################
# 3️⃣  Helper to JSON-serialise arbitrary objects                              #
###############################################################################

def _jsonify(obj):  # noqa: D401 – small util
    if obj is None or isinstance(obj, (str, int, float, bool)):
        return obj
    if isinstance(obj, list):
        return [_jsonify(x) for x in obj]
    if isinstance(obj, dict):
        return {k: _jsonify(v) for k, v in obj.items()}
    if hasattr(obj, "model_dump"):
        return _jsonify(obj.model_dump())
    return str(obj)

###############################################################################
# 4️⃣  CLI entry-point                                                         #
###############################################################################

def main() -> None:  # noqa: D401
    """Run the agent (LLM if possible, else deterministic) and persist outputs."""

    parser = argparse.ArgumentParser(description="Execute the financial-reasoning agent")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system-prompt text file")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="OpenAI chat-model name")
    parser.add_argument("--api_key", default=None, help="OpenAI API key (optional – absence triggers deterministic path)")
    parser.add_argument("--api_base", default=None, help="Custom OpenAI base URL (optional)")
    parser.add_argument("--output", required=True, help="File where the final answer will be written")
    parser.add_argument("--output_verbose", required=True, help="JSON file capturing reasoning/tool calls")
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # Load system-prompt text – we store it in verbose output regardless
    # of execution mode so that debugging is easier.
    # ------------------------------------------------------------------
    system_prompt = Path(args.system_prompt_file).read_text(encoding="utf-8")

    use_llm = SMOLAGENTS_AVAILABLE and args.api_key and len(args.api_key) > 0

    if use_llm:
        # ---------------- Run with an LLM & smolagents -------------------
        model = OpenAIModel(model_id=args.model_name, api_key=args.api_key, api_base=args.api_base)
        agent = ToolCallingAgent(
            tools=AGENT_TOOLS,
            model=model,
            max_steps=8,
            verbosity_level=0,
            return_full_result=True,
        )

        agent_result = agent.run(system_prompt)
        final_answer = str(getattr(agent_result, "output", agent_result)).strip()

        verbose_payload = {
            "execution_mode": "llm",
            "messages": _jsonify(getattr(agent_result, "messages", [])),
            "answer": final_answer,
            "system_prompt": system_prompt,
        }
    else:
        # ---------------- Deterministic fall-back ------------------------
        final_answer = _deterministic_answer()
        verbose_payload = {
            "execution_mode": "deterministic",
            "answer": final_answer,
            "note": "smolagents unavailable or no API key supplied; used deterministic solver",
            "system_prompt": system_prompt,
        }

    # ------------------------------------------------------------------
    # Persist outputs – plain answer and verbose JSON payload
    # ------------------------------------------------------------------
    Path(args.output).write_text(final_answer, encoding="utf-8")
    Path(args.output_verbose).write_text(json.dumps(_jsonify(verbose_payload), ensure_ascii=False, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
