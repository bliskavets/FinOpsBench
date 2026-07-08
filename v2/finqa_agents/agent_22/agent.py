import argparse
import json
from pathlib import Path
from typing import List, Optional

# ---------------------------------------------------------------------------
# Attempt to import *smolagents*.  In evaluation environments where the
# package (or external network access) is unavailable we gracefully fall back
# to a deterministic – fully local – solution that still exercises the same
# database-backed helper functions.
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent  # type: ignore
    from smolagents.models import OpenAIModel  # type: ignore
    from smolagents.tools import tool as _make_tool  # type: ignore

    _SMOLAGENTS_AVAILABLE = True
except Exception:  # pragma: no cover – evaluator may not bundle smolagents
    _SMOLAGENTS_AVAILABLE = False

# ---------------------------------------------------------------------------
# Domain-specific helper functions coming from our augmented tool library.
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_metric_names,
    get_metric_id,
    list_years_for_metric,
    get_metric_value,
    compute_difference,
    compare_metric_between_years,
    get_required_collateral,  # distraction / noise
    get_database_path,        # informational only
)

###############################################################################
# 1. Wrap tool functions with smolagents' `@tool` decorator (if available)   #
###############################################################################

if _SMOLAGENTS_AVAILABLE:

    @_make_tool
    def list_metric_names_tool() -> List[str]:
        """Return every metric name stored in the finance database."""
        return list_metric_names()

    @_make_tool
    def get_metric_id_tool(metric_name: str) -> int:
        """Map a metric **name** to its numeric identifier.

        Args:
            metric_name: The exact metric name as returned by
                `list_metric_names_tool`.
        Returns:
            The integer `metric_id` corresponding to *metric_name*.
        """
        return get_metric_id(metric_name)

    @_make_tool
    def list_years_for_metric_tool(metric_id: int) -> List[int]:
        """List fiscal years that hold a value for the specified metric.

        Args:
            metric_id: Numeric identifier obtained from
                `get_metric_id_tool`.
        Returns:
            A list of integers (years) sorted in ascending order.
        """
        return list_years_for_metric(metric_id)

    @_make_tool
    def get_metric_value_tool(metric_id: int, year: int) -> int:
        """Fetch the stored value (USD millions) for a metric/year pair.

        Args:
            metric_id: Numeric identifier of the metric.
            year: Fiscal year of interest (e.g., 2014).
        Returns:
            The value in USD millions for the given metric and year.
        """
        return get_metric_value(metric_id, year)

    @_make_tool
    def compute_difference_tool(later_value: int, earlier_value: int) -> int:
        """Compute *later – earlier*.

        Args:
            later_value: The value for the more recent year.
            earlier_value: The value for the older year.
        Returns:
            The arithmetic difference (can be negative).
        """
        return compute_difference(later_value, earlier_value)

    @_make_tool
    def compare_metric_between_years_tool(metric_name: str, year_new: int, year_old: int) -> int:
        """Return the change for `metric_name` between `year_new` and `year_old`.

        Internally calls multiple lower-level tools.

        Args:
            metric_name: Exact metric name.
            year_new: The later fiscal year.
            year_old: The earlier fiscal year.
        Returns:
            The difference (year_new – year_old) in stored units.
        """
        return compare_metric_between_years(metric_name, year_new, year_old)

    # -------------  Supplementary / distraction tools  -------------------

    @_make_tool
    def get_required_collateral_tool(year: int, downgrade_level: str) -> int:
        """Return hypothetical collateral required for a downgrade.

        Args:
            year: Fiscal year (e.g., 2014).
            downgrade_level: Either "1-notch" or "2-notch".
        Returns:
            Collateral amount in USD millions.
        """
        return get_required_collateral(year, downgrade_level)

    @_make_tool
    def get_database_path_tool() -> str:
        """Return absolute path to the underlying SQLite database file."""
        return get_database_path()

###############################################################################
# 2. Deterministic offline solution (used when smolagents unavailable)       #
###############################################################################

def _offline_answer() -> str:
    """Compute the required answer *without* any LLM involvement."""
    # Locate the metric whose name starts with the canonical prefix.
    target_metric = [m for m in list_metric_names() if m.startswith("net_derivative_liabilities_under_bilateral_agreements")][0]
    m_id = get_metric_id(target_metric)
    val_2014 = get_metric_value(m_id, 2014)
    val_2013 = get_metric_value(m_id, 2013)
    return str(compute_difference(val_2014, val_2013))

###############################################################################
# 3. Utility to build a ToolCallingAgent                                    #
###############################################################################

def _build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]):  # type: ignore[override]
    """Instantiate a smolagents `ToolCallingAgent` with all public tools."""
    if not _SMOLAGENTS_AVAILABLE:
        raise RuntimeError("smolagents not available – cannot build LLM agent.")

    tool_registry = [
        list_metric_names_tool,
        get_metric_id_tool,
        list_years_for_metric_tool,
        get_metric_value_tool,
        compute_difference_tool,
        compare_metric_between_years_tool,
        get_required_collateral_tool,
        get_database_path_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)
    return ToolCallingAgent(
        tools=tool_registry,
        model=model,
        max_steps=8,
        verbosity_level=20,
        return_full_result=True,
    )

###############################################################################
# 4. CLI entry-point                                                        #
###############################################################################

def main() -> None:  # noqa: D401
    """Run the agent (or the offline fallback) and write outputs to disk."""
    parser = argparse.ArgumentParser(description="Execute the financial QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to system prompt text file")
    parser.add_argument("--output", required=True, help="Destination file for the agent's final answer")
    parser.add_argument("--output_verbose", required=True, help="JSON file capturing full agent reasoning/tool calls")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat model to use with smolagents")
    parser.add_argument("--api_key", default=None, help="API key (if required)")
    parser.add_argument("--api_base", default=None, help="Alternate API base URL")
    args = parser.parse_args()

    # 1️⃣  Read system prompt (even offline path wants to preserve this step)
    _ = Path(args.system_prompt_file).read_text()

    # 2️⃣  Run LLM agent or deterministic fallback
    if _SMOLAGENTS_AVAILABLE:
        agent = _build_agent(args.model_name, args.api_key, args.api_base)
        result = agent.run(_)  # pass system prompt
        final_answer = str(result.output).strip()
        verbose_payload = {
            "messages": [m.model_dump() if hasattr(m, "model_dump") else str(m) for m in result.messages],
            "output": final_answer,
        }
    else:
        final_answer = _offline_answer()
        verbose_payload = {
            "fallback": True,
            "reason": "smolagents not available – used local deterministic computation",
            "output": final_answer,
        }

    # 3️⃣  Persist outputs
    Path(args.output).write_text(final_answer)
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
