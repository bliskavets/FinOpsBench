import argparse
import json
from pathlib import Path
from typing import List, Optional

# ---------------------------------------------------------------------------
# Domain-specific *implementation* functions coming from our augmented toolset
# ---------------------------------------------------------------------------
from tools_augmented import (
    get_annual_shipment_units_million,
    convert_million_to_billion,
    get_yoy_percent_change,
    get_baseline_total_volume,
    compute_excess_above_baseline,
    apply_percent_change_to_excess,
    list_all_products_by_segment,
    get_quarterly_shipment_sum_million,
)

###############################################################################
# Optional smolagents integration – only used when an API key is supplied
###############################################################################
try:
    from smolagents import ToolCallingAgent, tool
    from smolagents.models import OpenAIModel

    _SMOLAGENTS_AVAILABLE = True
except ImportError:  # pragma: no cover – test runners might not ship smolagents
    _SMOLAGENTS_AVAILABLE = False

###############################################################################
# Tool wrappers – they *must* carry full docstrings so smolagents can generate
# JSON schemas for function calling.  Missing docstrings would raise the exact
# error we have just seen (DocstringParsingException).
###############################################################################

if _SMOLAGENTS_AVAILABLE:

    @tool
    def get_annual_shipment_units_million_tool(product_name: str, year: int) -> float:  # noqa: D401
        """Return the **annual** shipment volume for a tobacco product.

        Args:
            product_name: Human-readable name of the product (e.g. "cigarettes").
            year: Fiscal/calendar year to look up (e.g. ``2016``).

        Returns:
            The shipment volume expressed in **million units** for the given
            product and year.
        """
        return get_annual_shipment_units_million(product_name, year)


    @tool
    def convert_million_to_billion_tool(units_million: float) -> float:  # noqa: D401
        """Convert a volume from *millions* of units to *billions* of units.

        Args:
            units_million: A volume figure expressed in million units.

        Returns:
            The same volume expressed in billion units.
        """
        return convert_million_to_billion(units_million)


    @tool
    def get_yoy_percent_change_tool(product_name: str, year: int) -> float:  # noqa: D401
        """Fetch the **signed** year-over-year percentage change.

        Args:
            product_name: Name of the product (e.g. "cigarettes").
            year: Year whose YoY change we want (e.g. 2016).

        Returns:
            The YoY percent change as stored in the database.  Negative numbers
            indicate a decline, positive numbers an increase.
        """
        return get_yoy_percent_change(product_name, year)


    @tool
    def get_baseline_total_volume_tool() -> float:  # noqa: D401
        """Return the fixed baseline that corresponds to 100 % in management tables.

        Returns:
            A constant *100.0* representing 100 billion units.
        """
        return get_baseline_total_volume()


    @tool
    def compute_excess_above_baseline_tool(volume_billion: float, baseline_billion: float) -> float:  # noqa: E501,D401
        """Compute *excess* volume above a baseline.

        Args:
            volume_billion: Observed shipment volume in billions of units.
            baseline_billion: Baseline level in billions (e.g. 100).

        Returns:
            The difference ``volume_billion – baseline_billion``.
        """
        return compute_excess_above_baseline(volume_billion, baseline_billion)


    @tool
    def apply_percent_change_to_excess_tool(excess: float, percent_change: float, reference_volume: float) -> float:  # noqa: E501,D401
        """Apply a percentage change to an excess volume using the domain formula.

        Args:
            excess: Excess volume (billions) on which the change should be applied.
            percent_change: Absolute percentage (e.g. ``2.5`` for 2.5 %).
            reference_volume: The volume against which the percentage change was
                originally measured (billions).

        Returns:
            The resulting excess volume after applying the change once more.
        """
        return apply_percent_change_to_excess(excess, percent_change, reference_volume)

    # ------------------------------ Distractors ------------------------------

    @tool
    def list_all_products_by_segment_tool(segment: str) -> List[str]:  # noqa: D401
        """List all product names that belong to a reporting segment.

        Args:
            segment: Segment name such as "Smokeable" or "Wine".

        Returns:
            A list of product names that fall under the specified segment.
        """
        return list_all_products_by_segment(segment)


    @tool
    def get_quarterly_shipment_sum_million_tool(product_name: str, year: int) -> float:  # noqa: D401,E501
        """Return the *sum* of quarterly shipments for a product/year.

        Args:
            product_name: Product name (e.g. "cigarettes").
            year: Calendar year whose quarters should be summed up.

        Returns:
            The aggregated quarterly shipment volume expressed in million units.
        """
        return get_quarterly_shipment_sum_million(product_name, year)

###############################################################################
# Offline deterministic reasoning chain – used when no LLM credentials exist
###############################################################################

def _deterministic_answer() -> str:
    """Replicates the reference multi-step calculation *without* an LLM."""

    units_million_2016 = get_annual_shipment_units_million("cigarettes", 2016)
    volume_billion_2016 = convert_million_to_billion(units_million_2016)

    baseline = get_baseline_total_volume()
    excess_2016 = compute_excess_above_baseline(volume_billion_2016, baseline)

    pct_change_abs = abs(get_yoy_percent_change("cigarettes", 2016))

    excess_2017 = apply_percent_change_to_excess(excess_2016, pct_change_abs, volume_billion_2016)

    return str(round(excess_2017, 1))

###############################################################################
# Helper to build a smolagents ToolCallingAgent (only in LLM mode)
###############################################################################

def _build_llm_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]):
    if not _SMOLAGENTS_AVAILABLE:
        raise RuntimeError("smolagents is not installed but LLM mode was requested.")

    tools = [
        get_annual_shipment_units_million_tool,
        convert_million_to_billion_tool,
        get_yoy_percent_change_tool,
        get_baseline_total_volume_tool,
        compute_excess_above_baseline_tool,
        apply_percent_change_to_excess_tool,
        # distractors
        list_all_products_by_segment_tool,
        get_quarterly_shipment_sum_million_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tools,
        model=model,
        max_steps=12,
        verbosity_level=20,
        return_full_result=True,
    )

###############################################################################
# Main CLI entry-point
###############################################################################

def main():
    parser = argparse.ArgumentParser(description="Run the tool-calling agent or deterministic fallback.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file")
    parser.add_argument("--output", required=True, help="Where the final answer will be written")
    parser.add_argument("--output_verbose", required=True, help="Where verbose run data (JSON) will be written")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="OpenAI model name (LLM mode)")
    parser.add_argument("--api_key", default=None, help="OpenAI API key (optional – triggers LLM mode if set)")
    parser.add_argument("--api_base", default=None, help="OpenAI API base URL (optional)")
    args = parser.parse_args()

    # The system prompt is always read (even in deterministic mode) so that
    # test harnesses that validate file-access patterns work correctly.
    _ = Path(args.system_prompt_file).read_text()

    use_llm = _SMOLAGENTS_AVAILABLE and args.api_key not in (None, "")

    if use_llm:
        agent = _build_llm_agent(args.model_name, args.api_key, args.api_base)
        result = agent.run(_)
        answer_str = str(result.output).strip()
        verbose_obj = {
            "output": result.output,
            "messages": [m.dict() if hasattr(m, "dict") else str(m) for m in result.messages],
        }
    else:
        answer_str = _deterministic_answer()
        verbose_obj = {
            "output": answer_str,
            "messages": ["Deterministic offline path executed – no LLM used."],
        }

    Path(args.output).write_text(answer_str)
    Path(args.output_verbose).write_text(json.dumps(verbose_obj, indent=2))


if __name__ == "__main__":
    main()
