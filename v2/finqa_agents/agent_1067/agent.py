import argparse
import json
import sys
from pathlib import Path
from typing import Optional, List

# ---------------------------------------------------------------------------
# OFF-LINE DETERMINISTIC FALLBACK (relies on the verified reference logic)
# ---------------------------------------------------------------------------
try:
    from correct_plan_augmented import derive_answer  # type: ignore
except ImportError as exc:  # pragma: no cover – should never occur
    raise SystemExit("Could not import correct_plan_augmented: " + str(exc))

# ---------------------------------------------------------------------------
# OPTIONAL LLM EXECUTION VIA THE *smolagents* LIBRARY
# ---------------------------------------------------------------------------
# We build the ToolCallingAgent *only* when the caller requests an actual
# model (i.e. --model_name is not "offline") *and* the smolagents package is
# available in the environment.
# ---------------------------------------------------------------------------

def _build_llm_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]):
    """Create and return a smolagents.ToolCallingAgent wired to our toolset.

    The function wraps every domain helper in a thin adapter that provides a
    fully-specified docstring so that *smolagents* can auto-generate a JSON
    schema for arguments & return types.
    """

    # Defer the heavy imports until we are *sure* we need them.
    from smolagents import ToolCallingAgent  # type: ignore
    from smolagents.models import OpenAIModel  # type: ignore
    from smolagents.tools import tool as _make_tool  # type: ignore

    # ----------------------- import raw helpers ----------------------------
    from tools_augmented import (  # noqa: WPS433 – late import keeps startup fast
        list_all_divisions as _list_all_divisions,
        list_all_metrics as _list_all_metrics,
        get_division_id as _get_division_id,
        get_metric_id as _get_metric_id,
        get_financial_value as _get_financial_value,
        list_metrics_for_division as _list_metrics_for_division,
        compute_percentage as _compute_percentage,
        round_to_whole as _round_to_whole,
        format_as_percentage_string as _format_as_percentage_string,
        get_random_operating_expense as _get_random_operating_expense,
        get_average_assets_for_division as _get_average_assets_for_division,
    )

    # --------------------- thin wrapper helpers ---------------------------
    @_make_tool
    def list_all_divisions() -> List[str]:
        """Return the names of all business divisions in the database.

        Returns:
            A list of division names sorted alphabetically.
        """
        return _list_all_divisions()

    @_make_tool
    def list_all_metrics() -> List[str]:
        """Return every metric tracked in the finance database.

        Returns:
            Alphabetically-sorted list of metric names.
        """
        return _list_all_metrics()

    @_make_tool
    def get_division_id(division_name: str) -> int:
        """Map a human-readable *division_name* to its internal numeric ID.

        Args:
            division_name: Exact (case-sensitive) name of the division.
        Returns:
            Surrogate integer identifier used as the primary key.
        """
        return _get_division_id(division_name)

    @_make_tool
    def get_metric_id(metric_name: str) -> int:
        """Convert a metric name into its internal numeric ID.

        Args:
            metric_name: Exact metric label, e.g. "net_interest_revenue".
        Returns:
            Integer primary-key for the metric.
        """
        return _get_metric_id(metric_name)

    @_make_tool
    def get_financial_value(division_id: int, metric_id: int, year: int) -> float:
        """Return the *value* recorded for a given (division, metric, year).

        Args:
            division_id: Surrogate key obtained from get_division_id().
            metric_id:   Surrogate key obtained from get_metric_id().
            year:        Fiscal year (e.g., 2010).
        Returns:
            Numeric amount stored in the database (millions of USD).
        """
        return _get_financial_value(division_id, metric_id, year)

    @_make_tool
    def list_metrics_for_division(division_name: str) -> List[str]:
        """List every metric that exists for the specified division.

        Args:
            division_name: Human-readable name, e.g. "Local Consumer Lending".
        Returns:
            Sorted list of metric names available for that division.
        """
        return _list_metrics_for_division(division_name)

    @_make_tool
    def compute_percentage(part: float, whole: float) -> float:
        """Compute (part / whole * 100).

        Args:
            part:  Numerator value.
            whole: Denominator value (must not be zero).
        Returns:
            The resulting percentage as a floating-point number.
        """
        return _compute_percentage(part, whole)

    @_make_tool
    def round_to_whole(value: float) -> int:
        """Round a numeric value to the nearest whole number.

        Args:
            value: Floating-point number to round.
        Returns:
            Rounded integer.
        """
        return _round_to_whole(value)

    @_make_tool
    def format_as_percentage_string(value: float) -> str:
        """Format a numeric value as a percentage string (e.g., 87%).

        Args:
            value: Integer or float to format.
        Returns:
            String with a trailing percent sign.
        """
        return _format_as_percentage_string(value)

    # ------------------- decoy / distraction tools ------------------------
    @_make_tool
    def get_random_operating_expense(year: int) -> float:
        """(Decoy) Return operating expense for Corporate/Other division.

        Args:
            year: Fiscal year.
        Returns:
            Operating expense in millions of USD.
        """
        return _get_random_operating_expense(year)

    @_make_tool
    def get_average_assets_for_division(division_name: str, year: int) -> float:
        """(Decoy) Return average assets for the given division and year.

        Args:
            division_name: Division name.
            year: Fiscal year.
        Returns:
            Average assets amount (millions of USD).
        """
        return _get_average_assets_for_division(division_name, year)

    # ------------------------ assemble agent -----------------------------
    toolset = [
        list_all_divisions,
        list_all_metrics,
        get_division_id,
        get_metric_id,
        get_financial_value,
        list_metrics_for_division,
        compute_percentage,
        round_to_whole,
        format_as_percentage_string,
        # decoys
        get_random_operating_expense,
        get_average_assets_for_division,
    ]

    llm = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=toolset,
        model=llm,
        max_steps=10,
        verbosity_level=1,
        return_full_result=True,
    )

# ---------------------------------------------------------------------------
# MAIN CLI ENTRY-POINT
# ---------------------------------------------------------------------------

def main() -> None:  # noqa: D401 – simple CLI wrapper
    parser = argparse.ArgumentParser(description="Run the synthetic finance QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file")
    parser.add_argument("--output", required=True, help="File where the agent's final answer will be written")
    parser.add_argument(
        "--output_verbose",
        required=True,
        help="JSON file that will contain the agent's verbose reasoning / tool history",
    )
    parser.add_argument("--model_name", default="offline", help="Model identifier for OpenAI chat completion")
    parser.add_argument("--api_key", default=None, help="OpenAI API key (optional)")
    parser.add_argument("--api_base", default=None, help="OpenAI API base URL (optional)")
    args = parser.parse_args()

    # Decide execution mode.
    offline_mode = args.model_name.lower() == "offline" or args.api_key is None

    if offline_mode:
        final_answer = derive_answer().strip()
        verbose_payload = {
            "mode": "offline",
            "steps": ["Executed deterministic derive_answer() from correct_plan_augmented.py"],
            "output": final_answer,
        }
    else:
        try:
            agent = _build_llm_agent(args.model_name, args.api_key, args.api_base)
        except ImportError as exc:  # pragma: no cover – smolagents not installed
            raise SystemExit(
                "smolagents library is not available. Either install it or run in offline mode via --model_name offline"
            ) from exc

        system_prompt = Path(args.system_prompt_file).read_text()
        agent_result = agent.run(system_prompt)
        final_answer = str(agent_result.output).strip()
        verbose_payload = {
            "mode": "llm",
            "messages": [str(m) for m in agent_result.messages],
            "output": final_answer,
        }

    # Persist outputs
    Path(args.output).write_text(final_answer)
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    # Ensure project root on sys.path so that `python agent.py …` works even
    # when executed from a sibling directory.
    repo_root = Path(__file__).resolve().parent
    if str(repo_root) not in sys.path:
        sys.path.insert(0, str(repo_root))

    main()
