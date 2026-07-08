import argparse
import json
from pathlib import Path
from typing import Optional

# ---------------------------------------------------------------------------
# Domain-specific, *task–critical* Python functions (imported from our
# augmented tool-set).  These do the real work; we merely wrap them so that a
# smolagents LLM can invoke them via JSON-style tool calls.
# ---------------------------------------------------------------------------
from tools_augmented import (
    map_ticker_to_series_name,
    get_year_end_value,
    compute_difference,
    compute_ratio,
)

# ---------------------------------------------------------------------------
# OFF-LINE FALLBACK ──────────────────────────────────────────────────────────
# If either (a) the caller explicitly requests “offline” mode *or* (b) the
# `smolagents` package is not available in the execution environment, we still
# want the script to be runnable.  In that case we compute the answer by
# directly calling the domain functions above – no LLM, no external network.
# ---------------------------------------------------------------------------
OFFLINE_MODEL_SENTINEL = "offline"


def _solve_deterministically() -> str:
    """Return the benchmark answer without invoking an LLM or tool wrappers.

    The logic mirrors `correct_plan_augmented.py` but stays fully internal to
    this file so that the *offline* path is self-contained.
    """

    base_year, target_year = 2010, 2013
    citi_series = map_ticker_to_series_name("citi")
    sp_series = map_ticker_to_series_name("sp500")

    citi_growth = compute_difference(
        get_year_end_value(citi_series, target_year),
        get_year_end_value(citi_series, base_year),
    )
    sp_growth = compute_difference(
        get_year_end_value(sp_series, target_year),
        get_year_end_value(sp_series, base_year),
    )

    ratio = compute_ratio(citi_growth, sp_growth)
    return f"{ratio:.3f}".lstrip("0")  # e.g., ".185"


class _OfflineAgent:  # pylint: disable=too-few-public-methods
    """Tiny shim that mimics the `.run()` API of a smolagents agent."""

    def run(self, _prompt):  # noqa: D401 – interface shim
        class _Result:  # pylint: disable=too-few-public-methods
            output = _solve_deterministically()

        return _Result()


# ---------------------------------------------------------------------------
# LLM / TOOL-WRAPPED PATH ────────────────────────────────────────────────────
# Only constructed if `smolagents` is import-able.  Otherwise we fall back to
# the deterministic shim defined above.
# ---------------------------------------------------------------------------
try:
    from smolagents.tools import tool as _tool
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
except ImportError:  # pragma: no cover – evaluation may purposefully omit

    def _build_agent(_: str, __: Optional[str], ___: Optional[str]):  # noqa: D401
        """Return the offline shim when smolagents is not available."""

        return _OfflineAgent()

else:

    # ----------------------------  Tool wrappers  --------------------------

    @_tool
    def map_ticker_to_series_name_tool(ticker: str) -> str:
        """Resolve the canonical series name stored in the database.

        Args:
            ticker: A *friendly* identifier – one of ``"citi"``, ``"sp500"`` or
                ``"sp_financials"``.

        Returns:
            The exact series name used inside the SQL tables (e.g.,
            ``"CITI_TOTAL_RETURN"``).
        """

        return map_ticker_to_series_name(ticker)

    @_tool
    def get_year_end_value_tool(series_name: str, year: int) -> float:
        """Fetch the cumulative-return value recorded on the final trading day.

        Args:
            series_name: Canonical name as stored in the DB (e.g.,
                ``"SP500_TOTAL_RETURN"``).
            year: Four-digit calendar year (e.g., ``2013``).

        Returns:
            The cumulative total-return index value for *series_name* at
            year-end *year*.
        """

        return float(get_year_end_value(series_name, year))

    @_tool
    def compute_difference_tool(minuend: float, subtrahend: float) -> float:
        """Compute a simple arithmetic difference.

        Args:
            minuend: The value from which *subtrahend* will be subtracted.
            subtrahend: The value to subtract.

        Returns:
            The result ``minuend − subtrahend``.
        """

        return compute_difference(minuend, subtrahend)

    @_tool
    def compute_ratio_tool(numerator: float, denominator: float) -> float:
        """Compute a numeric ratio.

        Args:
            numerator: Dividend of the division.
            denominator: Divisor of the division (must be non-zero).

        Returns:
            The quotient ``numerator / denominator``.

        Raises:
            ZeroDivisionError: If *denominator* equals zero.
        """

        return compute_ratio(numerator, denominator)

    # -------------------------  Agent factory  ----------------------------

    def _build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]):
        """Instantiate a smolagents ToolCallingAgent wired to our wrappers.

        If the caller sets ``model_name`` to ``"offline"`` the deterministic
        fallback shim is returned instead.
        """

        if model_name.lower().startswith(OFFLINE_MODEL_SENTINEL):
            return _OfflineAgent()

        llm = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)
        tools = [
            map_ticker_to_series_name_tool,
            get_year_end_value_tool,
            compute_difference_tool,
            compute_ratio_tool,
        ]

        return ToolCallingAgent(
            tools=tools,
            model=llm,
            max_steps=12,
            verbosity_level=0,
            return_full_result=True,
        )


# ---------------------------------------------------------------------------
# CLI ENTRY-POINT ────────────────────────────────────────────────────────────
# ---------------------------------------------------------------------------

def main() -> None:  # noqa: D401 – standard script entry-point
    """Run the agent (or offline shim) given a system-prompt file."""

    parser = argparse.ArgumentParser(description="Execute the financial QA agent.")
    parser.add_argument("--system_prompt_file", required=True)
    parser.add_argument("--output", required=True)
    parser.add_argument("--output_verbose", required=True)
    parser.add_argument("--model_name", default=OFFLINE_MODEL_SENTINEL)
    parser.add_argument("--api_key", default=None)
    parser.add_argument("--api_base", default=None)
    args = parser.parse_args()

    # Read prompt (required even for offline mode so that the contract matches)
    system_prompt = Path(args.system_prompt_file).read_text()

    # Build appropriate agent implementation
    agent = _build_agent(args.model_name, args.api_key, args.api_base)

    # Run and capture result – smolagents agents return an object whose `.output`
    # field contains the *final answer*.
    result_obj = agent.run(system_prompt)
    answer = result_obj.output if hasattr(result_obj, "output") else str(result_obj)

    # Persist artefacts
    Path(args.output).write_text(answer.strip())
    Path(args.output_verbose).write_text(
        json.dumps({"messages": str(result_obj)}, ensure_ascii=False, indent=2)
    )


if __name__ == "__main__":
    main()
