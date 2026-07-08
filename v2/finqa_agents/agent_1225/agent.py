import argparse
import json
from pathlib import Path
from typing import List, Optional, Any

# ---------------------------------------------------------------------------
# Domain-level tooling (backed by the augmented SQLite DB)
# ---------------------------------------------------------------------------
from tools_augmented import (
    get_entity_id,
    list_available_metrics,
    list_years_for_entity_metric,
    get_metric_value,
    compute_ratio,
    round_to_two_decimals,
    get_dividend_yield,
    get_random_peer_group_members,
)

# Metric code used for this benchmark
CUM_RET_5Y = "CUM_RET_5Y"

################################################################################
# OFF-LINE deterministic solver (used when model_name == "offline")
################################################################################

def _solve_offline() -> str:
    """Return the correct numeric answer deterministically (no LLM required)."""
    # Import helpers lazily so that they are available even if smolagents is NOT
    # installed (offline mode doesn’t rely on it).
    from correct_plan_augmented import (  # type: ignore
        _ensure_database_populated,
        choose_target_year,
    )

    # 0️⃣  Make sure DB is ready ---------------------------------------------------
    _ensure_database_populated()

    # 1️⃣  Resolve entity IDs ------------------------------------------------------
    cme_id = get_entity_id("CME Group Inc.")
    sp_id = get_entity_id("S&P 500")

    # 2️⃣  Decide target year ------------------------------------------------------
    years_cme = list_years_for_entity_metric(cme_id, CUM_RET_5Y)
    years_sp = list_years_for_entity_metric(sp_id, CUM_RET_5Y)
    target_year = choose_target_year(years_cme, years_sp, requested=2017, fallback=2007)

    # 3️⃣  Fetch metric values -----------------------------------------------------
    cme_val = get_metric_value(cme_id, target_year, CUM_RET_5Y)
    sp_val = get_metric_value(sp_id, target_year, CUM_RET_5Y)

    # 4️⃣  Compute & round ---------------------------------------------------------
    ratio = round_to_two_decimals(compute_ratio(cme_val, sp_val))
    return str(ratio)

################################################################################
# ONLINE (LLM-driven) execution via *smolagents*
################################################################################

def _build_llm_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]):
    """Create and return a *smolagents* ToolCallingAgent wired to our tools."""
    try:
        from smolagents.tools import tool as _make_tool  # type: ignore
        from smolagents.models import OpenAIModel  # type: ignore
        from smolagents import ToolCallingAgent  # type: ignore
    except ImportError as exc:
        raise ImportError(
            "Running with an online LLM requires the 'smolagents' package. "
            "Install it with `pip install smolagents` or run with --model_name offline."
        ) from exc

    # ---------------------------------------------------------------------
    # Wrap each helper as a *smolagents* tool with PROPER docstrings
    # ---------------------------------------------------------------------

    @_make_tool
    def get_entity_id_tool(entity_name: str) -> int:
        """Return the internal numeric identifier for a given entity.

        Args:
            entity_name: The exact (case-insensitive) human-readable name of the
                entity, e.g. "CME Group Inc." or "S&P 500".

        Returns:
            The integer *entity_id* used inside the database.
        """
        return get_entity_id(entity_name)

    @_make_tool
    def list_available_metrics_tool(entity_id: int) -> List[str]:
        """List all metric codes stored for an entity.

        Args:
            entity_id: The numeric ID obtained via ``get_entity_id_tool``.

        Returns:
            A list of metric-code strings such as "CUM_RET_5Y" or "DIV_YIELD".
        """
        return list_available_metrics(entity_id)

    @_make_tool
    def list_years_for_entity_metric_tool(entity_id: int, metric_code: str) -> List[int]:
        """Return the fiscal years available for the given (entity, metric).

        Args:
            entity_id: The numeric ID of the entity.
            metric_code: The code of the metric (e.g. "CUM_RET_5Y").

        Returns:
            A sorted list of integer years (e.g. ``[2006, 2007, 2008]``).
        """
        return list_years_for_entity_metric(entity_id, metric_code)

    @_make_tool
    def get_metric_value_tool(entity_id: int, year: int, metric_code: str) -> float:
        """Fetch the numeric value for an (entity, year, metric) triple.

        Args:
            entity_id: Internal numeric identifier of the entity.
            year: Fiscal year (e.g., 2010).
            metric_code: Metric code string, such as "CUM_RET_5Y".

        Returns:
            The metric value as a float.
        """
        return get_metric_value(entity_id, year, metric_code)

    @_make_tool
    def compute_ratio_tool(numerator: float, denominator: float) -> float:
        """Compute *numerator / denominator*.

        Args:
            numerator: The dividend (top) of the ratio.
            denominator: The divisor (bottom) of the ratio. Must be non-zero.

        Returns:
            The raw (non-rounded) ratio.
        """
        return compute_ratio(numerator, denominator)

    @_make_tool
    def round_to_two_decimals_tool(value: float) -> float:
        """Round a floating-point value to two decimal places.

        Args:
            value: The input number.

        Returns:
            The number rounded to two decimals (standard Python rounding).
        """
        return round_to_two_decimals(value)

    # ----------------------------- Distractor tools ------------------------------

    @_make_tool
    def get_dividend_yield_tool(entity_id: int, year: int) -> Optional[float]:
        """Return the dividend-yield percentage for an entity if available.

        Args:
            entity_id: Numeric identifier of the entity.
            year: Fiscal year of interest.

        Returns:
            Dividend yield as a float, or ``None`` if not stored in the DB.
        """
        return get_dividend_yield(entity_id, year)

    @_make_tool
    def get_random_peer_group_members_tool(peer_group_name: str) -> List[str]:
        """Get the members of a peer group (mostly a decoy for this task).

        Args:
            peer_group_name: Name of the peer group, e.g. "old_peer_group".

        Returns:
            A list of entity names belonging to the peer group.
        """
        return get_random_peer_group_members(peer_group_name)

    # Register tools with the agent ------------------------------------------------
    tool_objs = [
        get_entity_id_tool,
        list_available_metrics_tool,
        list_years_for_entity_metric_tool,
        get_metric_value_tool,
        compute_ratio_tool,
        round_to_two_decimals_tool,
        get_dividend_yield_tool,
        get_random_peer_group_members_tool,
    ]

    # Build model wrapper & agent --------------------------------------------------
    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)
    agent = ToolCallingAgent(
        tools=tool_objs,
        model=model,
        max_steps=12,
        verbosity_level=20,
        return_full_result=True,
    )
    return agent

################################################################################
# CLI entry-point
################################################################################

def main() -> None:  # noqa: D401
    """Run the agent (offline deterministic or LLM mode)."""
    parser = argparse.ArgumentParser(description="Financial-QA agent runner")
    parser.add_argument("--system_prompt_file", required=True, help="System prompt file path")
    parser.add_argument("--output", required=True, help="Path to write the agent's final answer")
    parser.add_argument("--output_verbose", required=True, help="JSON file with verbose trace")
    parser.add_argument("--model_name", default="offline", help="LLM name; use 'offline' for deterministic mode")
    parser.add_argument("--api_key", default=None, help="API key for the LLM provider (if needed)")
    parser.add_argument("--api_base", default=None, help="Custom API base URL (if using a proxy)")
    args = parser.parse_args()

    # ------------------------------ OFFLINE path ---------------------------------
    if args.model_name.lower() == "offline":
        final_answer = _solve_offline()
        verbose_obj: Any = {
            "mode": "offline",
            "answer": final_answer,
            "reasoning": "Computed via deterministic offline solver; no LLM calls performed.",
        }
    # ------------------------------ ONLINE path ----------------------------------
    else:
        system_prompt = Path(args.system_prompt_file).read_text()
        agent = _build_llm_agent(args.model_name, args.api_key, args.api_base)
        result = agent.run(system_prompt)
        final_answer = result.output.strip()
        verbose_obj = {
            "mode": "online",
            "answer": final_answer,
            "raw_result": str(result),
        }

    # ------------------------------ Persist outputs ------------------------------
    Path(args.output).write_text(final_answer)
    Path(args.output_verbose).write_text(json.dumps(verbose_obj, indent=2))

################################################################################
# Helper that test_agent.py can import directly
################################################################################

def offline_solve() -> str:  # noqa: D401
    """Expose deterministic answer for the test harness."""
    return _solve_offline()


if __name__ == "__main__":
    main()