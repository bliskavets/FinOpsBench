import argparse
import json
from pathlib import Path
from typing import List, Dict, Any, Optional

# ---------------------------------------------------------------------------
# Optional dependency: smolagents -------------------------------------------
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel  # we only need class reference
    from smolagents.tools import tool as _tool

    _SMOLAGENTS_AVAILABLE = True
except ImportError:  # pragma: no cover – library might be missing in some envs
    _SMOLAGENTS_AVAILABLE = False

# ---------------------------------------------------------------------------
# Import PUBLIC domain-specific functions from the augmented toolset
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_reporting_dates,
    list_facility_types,
    list_regions,
    get_record_ids,
    get_square_feet_by_record,
    sum_square_feet,
    format_percentage,
)

###############################################################################
# 1️⃣  Wrap domain functions so *smolagents* can introspect them ###############
###############################################################################
if _SMOLAGENTS_AVAILABLE:

    @_tool
    def list_reporting_dates_tool() -> List[str]:
        """Return every reporting date (YYYY-MM-DD) present in the database."""
        return list_reporting_dates()

    @_tool
    def list_facility_types_tool() -> List[str]:
        """Return the different facility-type names stored (e.g. owned, leased)."""
        return list_facility_types()

    @_tool
    def list_regions_tool() -> List[str]:
        """Return the geographic regions represented in the dataset."""
        return list_regions()

    @_tool
    def get_record_ids_tool(facility_type: str, region: str, report_date: str) -> List[int]:
        """Get *facilities* row-IDs matching (facility_type, region, report_date).

        Args:
            facility_type: Classification such as "owned" or "leased".
            region: Geographic region, e.g. "United States".
            report_date: ISO date (YYYY-MM-DD).

        Returns:
            A list of integer primary-key IDs (may be empty).
        """
        return get_record_ids(facility_type, region, report_date)

    @_tool
    def get_square_feet_by_record_tool(record_id: int) -> float:
        """Return square-footage (millions) for a single facilities record.

        Args:
            record_id: Primary-key ID in the *facilities* table.
        Returns:
            Square footage in millions (float). 0.0 if ID missing.
        """
        return get_square_feet_by_record(record_id)

    @_tool
    def sum_square_feet_tool(record_ids: List[int]) -> float:
        """Sum square-footage (millions) for a list of record IDs.

        Args:
            record_ids: List of primary-key integers.
        Returns:
            Aggregate square footage (float). 0.0 if list empty.
        """
        return sum_square_feet(record_ids)

    @_tool
    def format_percentage_tool(numerator: float, denominator: float) -> str:
        """Convert ratio into percentage string rounded to nearest integer.

        Args:
            numerator: Numerator value.
            denominator: Denominator value (must be non-zero).
        Returns:
            Percentage string such as "56%".
        """
        return format_percentage(numerator, denominator)

###############################################################################
# 2️⃣  Deterministic fallback computation with the public tools (no LLM) #######
###############################################################################
AS_OF_DATE = "2016-12-31"
FACILITY_TYPES = ["owned", "leased"]
US_REGION = "United States"
NON_US_REGION = "Other Countries"

def compute_answer_locally() -> str:
    """Compute the required percentage using the public tools directly."""
    us_total = 0.0
    overall_total = 0.0

    for ftype in FACILITY_TYPES:
        us_ids = get_record_ids(ftype, US_REGION, AS_OF_DATE)
        non_us_ids = get_record_ids(ftype, NON_US_REGION, AS_OF_DATE)

        us_sqft = sum_square_feet(us_ids)
        non_us_sqft = sum_square_feet(non_us_ids)

        us_total += us_sqft
        overall_total += us_sqft + non_us_sqft

    return format_percentage(us_total, overall_total)

###############################################################################
# 3️⃣  Helper: build ToolCallingAgent (only if smolagents available) ###########
###############################################################################
if _SMOLAGENTS_AVAILABLE:

    def _build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
        """Instantiate ToolCallingAgent wired to our wrapped tools."""
        tool_objects = [
            list_reporting_dates_tool,
            list_facility_types_tool,
            list_regions_tool,
            get_record_ids_tool,
            get_square_feet_by_record_tool,
            sum_square_feet_tool,
            format_percentage_tool,
        ]
        model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)
        return ToolCallingAgent(tools=tool_objects, model=model, max_steps=10, return_full_result=True)

###############################################################################
# 4️⃣  CLI entry-point #########################################################
###############################################################################

def main() -> None:
    parser = argparse.ArgumentParser(description="Run the facilities-percentage QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to system prompt text file")
    parser.add_argument("--output", required=True, help="File to write the agent's final answer")
    parser.add_argument("--output_verbose", required=True, help="JSON file for verbose trace output")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat model to use (smolagents mode)")
    parser.add_argument("--api_key", default=None, help="OpenAI API key (if required)")
    parser.add_argument("--api_base", default=None, help="OpenAI base URL (if needed)")
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # If smolagents available, run through LLM + tools; else use local calc
    # ------------------------------------------------------------------
    if _SMOLAGENTS_AVAILABLE:
        system_prompt = Path(args.system_prompt_file).read_text()
        agent = _build_agent(args.model_name, args.api_key, args.api_base)
        run_result = agent.run(system_prompt)
        final_answer = run_result.output.strip()

        # Extract whatever trace attributes are present in the RunResult object
        tool_trace: Any = None
        for attr in ("tool_call_trace", "tool_calls", "steps", "step_logs"):
            if hasattr(run_result, attr):
                tool_trace = getattr(run_result, attr)
                break

        verbose_payload: Dict[str, Any] = {
            "messages": str(run_result.messages),
            "tool_trace": str(tool_trace),
            "final_answer": final_answer,
        }
    else:
        # Library not available – fall back to deterministic computation
        final_answer = compute_answer_locally()
        verbose_payload = {
            "mode": "fallback_local_execution",
            "final_answer": final_answer,
        }

    # ------------------------------------------------------------------
    # Persist outputs
    # ------------------------------------------------------------------
    Path(args.output).write_text(final_answer)
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2, default=str))


if __name__ == "__main__":
    main()
