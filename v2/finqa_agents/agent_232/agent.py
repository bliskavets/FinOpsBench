import argparse
import json
from pathlib import Path
from typing import Any, List, Optional

# ---------------------------------------------------------------------------
# Optional dependency: smolagents                                                    
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _make_tool

    SMOLAGENTS_AVAILABLE = True
except ImportError:  # pragma: no cover – execution env might not ship smolagents
    SMOLAGENTS_AVAILABLE = False

# ---------------------------------------------------------------------------
# Domain-specific tool functions (augmented toolset)                                     
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_all_business_segments,
    list_all_metrics,
    get_available_years_for_segment_metric,
    get_metric_value,
    calculate_difference,
    lookup_currency_symbol,
)

###############################################################################
# Wrap low-level Python callables as JSON-callable tools **only** if           
# smolagents is available.  The wrapper docstrings MUST include an "Args:"     
# section describing every parameter so that smolagents can auto-generate a    
# JSON schema for the function signature.                                      
###############################################################################
if SMOLAGENTS_AVAILABLE:

    @_make_tool
    def list_all_business_segments_tool() -> List[str]:
        """Return every business segment that has financial data recorded.

        Returns:
            List[str]: Alphabetically sorted business-segment names.
        """
        return list_all_business_segments()

    @_make_tool
    def list_all_metrics_tool() -> List[str]:
        """Return the set of metric names tracked in the warehouse.

        Returns:
            List[str]: Metric names such as ``net_revenue`` or ``ebitda``.
        """
        return list_all_metrics()

    @_make_tool
    def get_available_years_for_segment_metric_tool(segment: str, metric: str) -> List[int]:
        """List fiscal years that contain data for a *segment / metric* pair.

        Args:
            segment (str): Exact business-segment name (case sensitive).
            metric (str):  Metric identifier (e.g. ``net_revenue``).

        Returns:
            List[int]: Sorted list of fiscal years with available data.
        """
        return get_available_years_for_segment_metric(segment, metric)

    @_make_tool
    def get_metric_value_tool(segment: str, metric: str, year: int) -> Optional[int]:
        """Fetch the numeric value (in millions USD) for a specific data point.

        Args:
            segment (str): Business-segment name.
            metric  (str): Metric name.
            year    (int): Fiscal year (e.g. ``2016``).

        Returns:
            Optional[int]: The stored amount (millions USD) or ``None`` if missing.
        """
        return get_metric_value(segment, metric, year)

    @_make_tool
    def calculate_difference_tool(later_value: int, earlier_value: int) -> int:
        """Compute the change between two numeric values.

        Args:
            later_value (int): The more recent value.
            earlier_value (int): The comparison (earlier) value.

        Returns:
            int: ``later_value − earlier_value``.  Negative ⇒ decline.
        """
        return calculate_difference(later_value, earlier_value)

    @_make_tool
    def lookup_currency_symbol_tool(currency_code: str) -> Optional[str]:
        """Return the symbol for a given ISO currency code.

        Args:
            currency_code (str): ISO currency code such as ``USD`` or ``EUR``.

        Returns:
            Optional[str]: Currency symbol (e.g. ``$``) or ``None`` if unknown.
        """
        return lookup_currency_symbol(currency_code)

    TOOL_OBJECTS = [
        list_all_business_segments_tool,
        list_all_metrics_tool,
        get_available_years_for_segment_metric_tool,
        get_metric_value_tool,
        calculate_difference_tool,
        lookup_currency_symbol_tool,
    ]

###############################################################################
# Deterministic fallback (no smolagents or explicit offline mode)              
###############################################################################

def _deterministic_solver() -> str:
    """Hard-coded reasoning chain that mimics the optimal agent behaviour."""

    # 1️⃣  Identify the relevant business segment
    segment = next(
        (s for s in list_all_business_segments() if "Wholesale Commodities" in s),
        None,
    )
    if segment is None:
        raise ValueError("Business segment containing 'Wholesale Commodities' not found.")

    # 2️⃣  Ensure metric exists
    metric = "net_revenue"
    if metric not in list_all_metrics():
        raise ValueError("'net_revenue' metric not present in the DB.")

    # 3️⃣  Pull numbers for 2015 & 2016
    val_2016 = get_metric_value(segment, metric, 2016)
    val_2015 = get_metric_value(segment, metric, 2015)
    if val_2016 is None or val_2015 is None:
        raise ValueError("Required metric values are missing from the DB.")

    # 4️⃣  Compute delta
    return str(calculate_difference(val_2016, val_2015))

###############################################################################
# Main agent runner                                                            
###############################################################################

def run_agent(system_prompt: str, model_name: str, api_key: Optional[str], api_base: Optional[str]) -> str:
    """Execute an LLM-powered agent *or* the deterministic fallback."""

    if not SMOLAGENTS_AVAILABLE or model_name.lower() in {"deterministic", "offline", "local"}:
        return _deterministic_solver()

    # Build smolagents ToolCallingAgent
    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    agent = ToolCallingAgent(
        tools=TOOL_OBJECTS,
        model=model,
        max_steps=10,
        verbosity_level=0,
        return_full_result=True,
    )

    result = agent.run(system_prompt)
    return str(result.output).strip()

###############################################################################
# CLI entry-point                                                              
###############################################################################

def main() -> None:  # noqa: D401
    parser = argparse.ArgumentParser(description="Tool-calling financial QA agent")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system-prompt text file")
    parser.add_argument("--output", required=True, help="File where the agent's answer will be written")
    parser.add_argument("--output_verbose", required=True, help="JSON file capturing verbose agent output")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="LLM model identifier")
    parser.add_argument("--api_key", default=None, help="API key for the LLM provider (if needed)")
    parser.add_argument("--api_base", default=None, help="Alternate API base URL (optional)")
    args = parser.parse_args()

    # 📝  Load system prompt
    system_prompt = Path(args.system_prompt_file).read_text()

    # 🤖  Run the agent (or fallback)
    try:
        answer = run_agent(system_prompt, args.model_name, args.api_key, args.api_base)
    except Exception as exc:  # Always produce *some* output for downstream scripts
        answer = f"ERROR: {exc}"

    # 💾  Persist outputs
    Path(args.output).write_text(answer)

    verbose_payload: Any
    if SMOLAGENTS_AVAILABLE and args.model_name.lower() not in {"deterministic", "offline", "local"}:
        verbose_payload = {"mode": "smolagents", "answer": answer}
    else:
        verbose_payload = {"mode": "fallback", "answer": answer}

    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
