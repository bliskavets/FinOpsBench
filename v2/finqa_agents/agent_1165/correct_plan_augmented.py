import argparse
from typing import Optional

from tools_augmented import (
    list_available_indicators,
    get_indicator_id,
    get_indicator_value,
    compute_percentage_change,
)


# -----------------------------------------------------------------------------
# Helper utilities (pure-Python – no DB access)
# -----------------------------------------------------------------------------

def _format_percentage(value: float) -> str:
    """Return a human-friendly percent string (e.g. "8%" or "8.33%")"""
    if abs(value - round(value)) < 1e-6:
        return f"{int(round(value))}%"
    return f"{value:.2f}%"


# -----------------------------------------------------------------------------
# Core logic – this mimics the reasoning steps an LLM agent is expected to take
# when only the *augmented* tools are available.
# -----------------------------------------------------------------------------

def solve() -> str:
    """Compute the percentage change in the risk-free rate from 2009 → 2010."""

    # 1. Discover which indicators exist so we can locate the correct series.
    indicators = list_available_indicators()
    if "RISK_FREE_RATE" not in indicators:
        raise ValueError("The required indicator 'RISK_FREE_RATE' is missing in DB.")

    # 2. Translate the human-readable name into an internal numeric ID.
    risk_free_id: Optional[int] = get_indicator_id("RISK_FREE_RATE")
    if risk_free_id is None:
        raise ValueError("Could not resolve indicator ID for RISK_FREE_RATE.")

    # 3. Retrieve the yearly values (more than one hop by design).
    rate_2009: Optional[float] = get_indicator_value(2009, risk_free_id)
    rate_2010: Optional[float] = get_indicator_value(2010, risk_free_id)

    if rate_2009 is None or rate_2010 is None:
        raise ValueError("Missing risk-free rate data for one of the requested years.")

    # 4. Mathematical computation delegated to the dedicated helper.
    pct_change = compute_percentage_change(rate_2010, rate_2009)

    # 5. Present the answer exactly as required by the evaluation harness.
    return _format_percentage(pct_change)


# -----------------------------------------------------------------------------
# CLI entry-point
# -----------------------------------------------------------------------------

def main(output_path: str):
    answer = solve()
    with open(output_path, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Compute the correct answer using the AUGMENTED tool stack.")
    parser.add_argument("--output", required=True, help="File where the answer will be written.")
    args = parser.parse_args()

    main(args.output)
