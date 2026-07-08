import argparse
import json
from pathlib import Path
from typing import List, Optional

# ---------------------------------------------------------------------------
# Import the *real* domain-level functions that actually hit the database
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_available_line_items,
    list_business_segments,
    get_line_item_total,
    get_segment_allocations,
    sum_segment_allocations,
    calculate_year_over_year_change,
    interpret_working_capital_change,
)

###############################################################################
# Helper – fallback deterministic execution path (no LLM required)            #
###############################################################################

def _deterministic_answer() -> int:
    """Return the correct answer without the help of an LLM.

    This is used when the script is invoked with `--model_name debug` so that
    CI / unit-tests do not require network calls.
    """
    delta = calculate_year_over_year_change("Receivables", 2014, 2015)
    return interpret_working_capital_change("Receivables", delta)

###############################################################################
# LLM execution path (smolagents)                                             #
###############################################################################


def _run_llm_agent(
    system_prompt: str,
    model_name: str,
    api_key: Optional[str],
    api_base: Optional[str],
):
    """Run a `smolagents` ToolCallingAgent and return `(answer, verbose_json)`."""

    try:
        from smolagents import ToolCallingAgent
        from smolagents.models import OpenAIModel
        from smolagents.tools import tool as _make_tool
    except ImportError as exc:  # pragma: no cover
        raise ImportError(
            "The 'smolagents' package is required. Install it with `pip install smolagents`."
        ) from exc

    # ------------------------------------------------------------------
    # 1️⃣  Wrap each low-level function with the decorator that makes it
    #     discoverable by *smolagents*.  **IMPORTANT**: Every docstring must
    #     list *all* parameters so that the JSON-schema generator is happy.
    # ------------------------------------------------------------------

    @_make_tool
    def list_available_line_items_tool() -> List[str]:  # type: ignore[valid-type]
        """List all balance-sheet line-item names.

        Returns:
            A list of line-item names sorted alphabetically.
        """
        return list_available_line_items()

    @_make_tool
    def list_business_segments_tool() -> List[str]:  # type: ignore[valid-type]
        """List all business-segment names.

        Returns:
            A list of segment names such as *Americas*, *EMEA*, *Asia*.
        """
        return list_business_segments()

    @_make_tool
    def get_line_item_total_tool(line_item: str, year: int) -> int:
        """Retrieve the consolidated amount for a balance-sheet line item.

        Args:
            line_item: Name of the balance-sheet line item (e.g., "Receivables").
            year: Fiscal year (e.g., 2015).

        Returns:
            The reported amount in *millions* of USD.
        """
        return get_line_item_total(line_item, year)

    @_make_tool
    def get_segment_allocations_tool(line_item: str, year: int) -> str:
        """Return the breakdown of a line-item across segments as JSON.

        Args:
            line_item: Name of the balance-sheet line item.
            year: Fiscal year.

        Returns:
            A JSON-encoded list with keys ``segment`` and ``amount``.
        """
        return get_segment_allocations(line_item, year)

    @_make_tool
    def sum_segment_allocations_tool(segment_allocations_json: str) -> int:
        """Sum the amounts contained in a segment-allocation JSON string.

        Args:
            segment_allocations_json: JSON string returned by
                ``get_segment_allocations_tool``.

        Returns:
            The total amount (in millions of USD).
        """
        return sum_segment_allocations(segment_allocations_json)

    @_make_tool
    def calculate_year_over_year_change_tool(
        line_item: str, base_year: int, comparison_year: int
    ) -> int:
        """Calculate the year-over-year change for a line item.

        Args:
            line_item: Balance-sheet line item (e.g., "Receivables").
            base_year: The earlier year (e.g., 2014).
            comparison_year: The later year (e.g., 2015).

        Returns:
            ``amount_comparison_year – amount_base_year`` (in millions of USD).
        """
        return calculate_year_over_year_change(line_item, base_year, comparison_year)

    @_make_tool
    def interpret_working_capital_change_tool(line_item: str, change: int) -> int:
        """Translate a working-capital balance change into its CFO impact.

        Args:
            line_item: Working-capital line item (e.g., "Receivables").
            change: Year-over-year balance change (in millions of USD).

        Returns:
            The cash-flow impact (in millions of USD).  For Receivables and
            Inventory the CFO impact equals **–change**.
        """
        return interpret_working_capital_change(line_item, change)

    # ------------------------------------------------------------------
    # 2️⃣  Register tools & create the LLM agent
    # ------------------------------------------------------------------

    tool_objects = [
        list_available_line_items_tool,
        list_business_segments_tool,
        get_line_item_total_tool,
        get_segment_allocations_tool,
        sum_segment_allocations_tool,
        calculate_year_over_year_change_tool,
        interpret_working_capital_change_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)
    agent = ToolCallingAgent(tools=tool_objects, model=model, max_steps=10, return_full_result=True)

    result = agent.run(system_prompt)
    verbose_json = json.dumps({"messages": result.messages}, default=str)
    return result.output, verbose_json

###############################################################################
# CLI entry-point                                                             #
###############################################################################


def main():
    parser = argparse.ArgumentParser(description="Run the financial QA agent (smolagents based).")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file.")
    parser.add_argument("--model_name", default="debug", help="LLM model ID or 'debug' to skip LLM calls.")
    parser.add_argument("--api_key", default=None, help="API key for the LLM provider (if needed).")
    parser.add_argument("--api_base", default=None, help="Custom base URL for the LLM provider (optional).")
    parser.add_argument("--output", required=True, help="Path where the agent's answer will be written.")
    parser.add_argument(
        "--output_verbose",
        required=True,
        help="Path where verbose trace (JSON) will be written.",
    )
    args = parser.parse_args()

    system_prompt = Path(args.system_prompt_file).read_text()

    # ----------------------- choose execution path -----------------------
    if args.model_name.lower() == "debug":
        answer = _deterministic_answer()
        verbose_payload = {
            "mode": "debug",
            "steps": [
                {
                    "tool": "calculate_year_over_year_change",
                    "output": calculate_year_over_year_change("Receivables", 2014, 2015),
                },
                {"tool": "interpret_working_capital_change", "output": answer},
            ],
        }
    else:
        answer, verbose_json = _run_llm_agent(
            system_prompt=system_prompt,
            model_name=args.model_name,
            api_key=args.api_key,
            api_base=args.api_base,
        )
        verbose_payload = {"mode": "llm", "trace": json.loads(verbose_json)}

    # ---------------------------- persist outputs ---------------------------
    Path(args.output).write_text(str(answer).strip())
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
