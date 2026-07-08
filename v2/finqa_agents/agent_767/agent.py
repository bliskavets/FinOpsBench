import argparse
import json
from pathlib import Path
from typing import List, Tuple, Optional

# ---------------------------------------------------------------------------
# External dependency: smolagents
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _tool
except ImportError as exc:  # pragma: no cover
    raise ImportError(
        "The 'smolagents' package is required for agent execution. "
        "Install it via `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific helpers from our augmented tool-set
# ---------------------------------------------------------------------------
from tools_augmented import (
    get_month_id,
    get_month_name,
    get_quarter_of_month,
    get_monthly_shares_purchased_thousands,
    list_month_ids_in_quarter,
    get_quarter_total_shares_thousands,
    sum_monthly_shares_for_month_ids,
    calculate_percentage,
    list_all_repurchase_program_codes,
    get_repurchase_program_details,
)

# ---------------------------------------------------------------------------
# Helper – wrap raw Python functions as "smolagents" Tool objects
# ---------------------------------------------------------------------------


def _make_wrapped_tools():
    """Return a list of smolagents.Tool objects exposing our helpers.

    Each wrapper supplies a detailed docstring because *smolagents* parses it to
    build the JSON schema sent to the LLM for function-calling.
    """

    @_tool
    def get_month_id_tool(month_name: str) -> int:
        """Lookup internal month identifier.

        Args:
            month_name: English month name such as "December" (case-insensitive).
        Returns:
            Integer primary-key ID representing the month in the database.
        """
        return get_month_id(month_name)

    @_tool
    def get_month_name_tool(month_id: int) -> str:
        """Reverse month lookup (ID → name).

        Args:
            month_id: Primary-key ID of the month.
        Returns:
            Canonical English month name, e.g. "December".
        """
        return get_month_name(month_id)

    @_tool
    def get_quarter_of_month_tool(month_name: str) -> int:
        """Determine fiscal quarter for a given month.

        Args:
            month_name: Month name (e.g. "December").
        Returns:
            Quarter number (1-4) in which the month falls.
        """
        return get_quarter_of_month(month_name)

    @_tool
    def get_monthly_shares_purchased_thousands_tool(month_name: str, year: int) -> int:
        """Fetch monthly repurchase volume.

        Args:
            month_name: Month name (e.g. "December").
            year: Four-digit fiscal year (e.g. 2018).
        Returns:
            Shares repurchased during the month expressed in *thousands*.
        """
        return get_monthly_shares_purchased_thousands(month_name, year)

    @_tool
    def list_month_ids_in_quarter_tool(quarter: int) -> List[int]:
        """List all month IDs that form the specified quarter.

        Args:
            quarter: Quarter number 1-4.
        Returns:
            Ordered list of month IDs belonging to that quarter.
        """
        return list_month_ids_in_quarter(quarter)

    @_tool
    def get_quarter_total_shares_thousands_tool(year: int, quarter: int) -> int:
        """Total shares repurchased within a quarter.

        Args:
            year: Fiscal year (e.g. 2018).
            quarter: Quarter number (1-4).
        Returns:
            Aggregate number of shares (in thousands) bought in the period.
        """
        return get_quarter_total_shares_thousands(year, quarter)

    @_tool
    def sum_monthly_shares_for_month_ids_tool(year: int, month_ids: List[int]) -> int:
        """Utility: sum monthly figures for a custom month set.

        Args:
            year: Fiscal year.
            month_ids: List of month primary-key IDs.
        Returns:
            Sum of *thousands* of shares repurchased across the provided months.
        """
        return sum_monthly_shares_for_month_ids(year, month_ids)

    @_tool
    def calculate_percentage_tool(part: int, whole: int, decimals: int = 1) -> float:
        """Compute percentage with rounding.

        Args:
            part: Numerator value.
            whole: Denominator value.
            decimals: Number of decimal places (default 1).
        Returns:
            Percentage (e.g. 56.2).
        """
        return calculate_percentage(part, whole, decimals)

    # ---------------- Optional / distracting tools ---------------- #

    @_tool
    def list_all_repurchase_program_codes_tool() -> List[str]:
        """Return all share-repurchase programme codes (noise).

        Args:
        Returns:
            List of programme code strings.
        """
        return list_all_repurchase_program_codes()

    @_tool
    def get_repurchase_program_details_tool(program_code: str) -> Tuple[str, str, int]:
        """Fetch meta-data for a repurchase programme (distractor).

        Args:
            program_code: Code obtained from `list_all_repurchase_program_codes`.
        Returns:
            Tuple ``(start_date, end_date, max_shares_millions)``.
        """
        return get_repurchase_program_details(program_code)

    return [
        get_month_id_tool,
        get_month_name_tool,
        get_quarter_of_month_tool,
        get_monthly_shares_purchased_thousands_tool,
        list_month_ids_in_quarter_tool,
        get_quarter_total_shares_thousands_tool,
        sum_monthly_shares_for_month_ids_tool,
        calculate_percentage_tool,
        list_all_repurchase_program_codes_tool,
        get_repurchase_program_details_tool,
    ]

# ---------------------------------------------------------------------------
# Build the ToolCallingAgent instance
# ---------------------------------------------------------------------------

def build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Instantiate and return a ToolCallingAgent wired to our tools & model."""
    tools = _make_wrapped_tools()
    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)
    return ToolCallingAgent(
        tools=tools,
        model=model,
        max_steps=12,       # generous step budget
        verbosity_level=20, # include reasoning trace for debugging
        return_full_result=True,
    )

# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------

def main() -> None:
    parser = argparse.ArgumentParser(description="Run the tool-enabled QA agent on the supplied system prompt.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat model to use")
    parser.add_argument("--api_key", default=None, help="OpenAI API key (if required)")
    parser.add_argument("--api_base", default=None, help="OpenAI API base URL (optional)")
    parser.add_argument("--output", required=True, help="File to write the agent's final short answer")
    parser.add_argument("--output_verbose", required=True, help="JSON file to dump full agent trace & answer")
    args = parser.parse_args()

    # 1️⃣ Read system prompt
    system_prompt = Path(args.system_prompt_file).read_text(encoding="utf-8")

    # 2️⃣ Build and execute the agent
    agent = build_agent(args.model_name, args.api_key, args.api_base)
    result = agent.run(system_prompt)

    # 3️⃣ Persist outputs
    Path(args.output).write_text(result.output.strip(), encoding="utf-8")

    verbose_payload = {
        "answer": result.output,
        "messages": [m.model_dump() if hasattr(m, "model_dump") else str(m) for m in result.messages],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()