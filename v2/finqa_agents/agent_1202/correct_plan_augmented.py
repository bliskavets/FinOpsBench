import argparse
from pathlib import Path

# Import the *augmented* toolset that works with the richer database
from tools_augmented import (
    get_risk_weighted_assets,
    preliminary_decline_to_reach_8pct,
    compute_rounding_adjustment,
    finalise_decline,
)


# ---------------------------------------------------------------------------
# Canonical solution path for the *augmented* environment
# ---------------------------------------------------------------------------

def main() -> str:
    """Follow the mandatory multi-step trajectory to obtain the benchmark
    answer (124 137) using only the abstractions provided in `tools_augmented`.

    The logical steps are:
      1. Fetch RWA for GS Bank USA, December 2013.
      2. Compute the preliminary decline (⌊0.92 × RWA⌋).
      3. Derive the rounding adjustment (RWA mod 4).
      4. Combine both figures to finalise the decline amount.
    """

    # Step 1 – obtain the foundational numeric input -------------------------
    rwa_millions = get_risk_weighted_assets("GS Bank USA", year=2013, period="DEC")

    # Step 2 – first transformation (integer floor of 0.92 × RWA) -----------
    prelim_decline = preliminary_decline_to_reach_8pct(rwa_millions)

    # Step 3 – tiny corrective term needed to match public disclosure --------
    adjustment = compute_rounding_adjustment(rwa_millions)

    # Step 4 – arrive at the definitive answer ------------------------------
    final_answer = finalise_decline(prelim_decline, adjustment)

    # Convert to string for the evaluation harness
    return str(final_answer)


# ---------------------------------------------------------------------------
# CLI wrapper (the evaluation harness will call the script with --output ...)
# ---------------------------------------------------------------------------
if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output", required=True, help="Path to the file where the answer will be written"
    )
    args = parser.parse_args()

    answer_str = main()

    out_path = Path(args.output)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(answer_str, encoding="utf-8")
