import argparse
import json
from pathlib import Path
from typing import List, Optional

# ---------------------------------------------------------------------------
# Domain-specific helpers coming from the *augmented* tool layer
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_snapshot_dates,
    list_component_types_for_snapshot,
    get_component_amount,
    sum_components,
    simple_math_percentage,
)

################################################################################
# 1. 100 % deterministic path (used when model_name == "__offline__")        #
################################################################################

def _deterministic_answer() -> str:
    """Return the correct answer without consulting an LLM.

    Steps (mirrors correct_plan_augmented.py):
        1. Locate the 2015-12-31 snapshot (or the latest ≤ that date).
        2. Retrieve the HELOC component amount and total portfolio amount.
        3. Compute and round the percentage share.
    """
    target_date = "2015-12-31"

    # 1️⃣  discover snapshots
    available = list_snapshot_dates()
    if target_date not in available:
        earlier = [d for d in available if d <= target_date]
        if not earlier:
            raise RuntimeError("No suitable snapshot present in DB.")
        target_date = sorted(earlier)[-1]

    # 2️⃣  pull numeric amounts
    heloc_amt = get_component_amount(target_date, "HELOC")
    if heloc_amt is None:
        raise RuntimeError(f"HELOC component missing for {target_date}")

    component_types: List[str] = list_component_types_for_snapshot(target_date)
    total_amt = sum_components(target_date, component_types)

    pct = round(simple_math_percentage(heloc_amt, total_amt))
    return f"{pct}%"

################################################################################
# 2.  smolagents integration (interactive, tool-calling LLM)                  #
################################################################################

def _build_tools_for_smolagents():  # pragma: no cover – heavy import
    """Create smolagents-compatible wrappers around our low-level helpers."""

    try:
        from smolagents.tools import tool as _make_tool
    except ImportError as exc:  # pragma: no cover
        raise ImportError(
            "The 'smolagents' package is required for interactive mode. "
            "Install it via `pip install smolagents`."
        ) from exc

    @_make_tool
    def list_snapshot_dates_tool() -> List[str]:
        """Return every snapshot date held in the synthetic database."""
        return list_snapshot_dates()

    @_make_tool
    def list_component_types_for_snapshot_tool(snapshot_date: str) -> List[str]:
        """List portfolio component types recorded on a specific date.

        Args:
            snapshot_date: The snapshot date in "YYYY-MM-DD" format.
        Returns:
            A list of component type strings, e.g. ["FixedRate", "HELOC"].
        """
        return list_component_types_for_snapshot(snapshot_date)

    @_make_tool
    def get_component_amount_tool(snapshot_date: str, component_type: str) -> float:
        """Fetch a single component amount for a given snapshot.

        Args:
            snapshot_date: The date ("YYYY-MM-DD") of the snapshot.
            component_type: The component label, e.g. "HELOC".
        Returns:
            Amount in **billions of USD** for that component.
        """
        value = get_component_amount(snapshot_date, component_type)
        if value is None:
            raise ValueError("Component not found for given snapshot date.")
        return value

    @_make_tool
    def sum_components_tool(snapshot_date: str, component_types: List[str]) -> float:  # type: ignore[list-item]
        """Sum several component amounts for the chosen snapshot.

        Args:
            snapshot_date: The snapshot date ("YYYY-MM-DD").
            component_types: List of component type strings to be summed.
        Returns:
            Sum of the requested components **in billions of USD**.
        """
        total = sum_components(snapshot_date, component_types)
        if total is None:
            raise ValueError("Snapshot date not present in database.")
        return total

    @_make_tool
    def simple_math_percentage_tool(part: float, whole: float) -> float:
        """Compute an ordinary percentage.

        Args:
            part: The numerator of the ratio.
            whole: The denominator of the ratio.
        Returns:
            100 × *part* ÷ *whole* as a floating-point number.
        """
        return simple_math_percentage(part, whole)

    return [
        list_snapshot_dates_tool,
        list_component_types_for_snapshot_tool,
        get_component_amount_tool,
        sum_components_tool,
        simple_math_percentage_tool,
    ]


def _build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]):  # pragma: no cover
    """Instantiate a smolagents.ToolCallingAgent wired to our tools."""
    from smolagents import ToolCallingAgent  # local import keeps offline path light
    from smolagents.models import OpenAIModel

    tools = _build_tools_for_smolagents()
    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tools,
        model=model,
        max_steps=10,
        return_full_result=True,
    )

################################################################################
# 3.  CLI entry-point                                                          #
################################################################################

def main():  # noqa: D401
    """Run agent (offline or interactive) and save outputs as required."""
    parser = argparse.ArgumentParser(description="Run the Citi HELOC-share agent.")
    parser.add_argument("--system_prompt_file", required=True, help="System prompt text file")
    parser.add_argument("--output", required=True, help="File for final answer")
    parser.add_argument("--output_verbose", required=True, help="JSON file for verbose output")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat-model name")
    parser.add_argument("--api_key", default=None, help="Model provider API key")
    parser.add_argument("--api_base", default=None, help="Optional custom API base URL")
    args = parser.parse_args()

    system_prompt = Path(args.system_prompt_file).read_text()

    # ------------------------ OFFLINE deterministic path --------------------
    if args.model_name == "__offline__":
        answer = _deterministic_answer()
        Path(args.output).write_text(answer)
        Path(args.output_verbose).write_text(json.dumps({"mode": "offline", "answer": answer}))
        return

    # ------------------------ Interactive LLM path --------------------------
    agent = _build_agent(args.model_name, args.api_key, args.api_base)
    result = agent.run(system_prompt)

    final_answer = result.output if hasattr(result, "output") else str(result)

    Path(args.output).write_text(final_answer.strip())
    # Persist messages for debugging if available
    messages_serialised = [
        m.to_dict() if hasattr(m, "to_dict") else str(m) for m in getattr(result, "messages", [])
    ]
    Path(args.output_verbose).write_text(json.dumps({"answer": final_answer, "messages": messages_serialised}))


if __name__ == "__main__":
    main()