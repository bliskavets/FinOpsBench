import argparse
from pathlib import Path

# Import the high-level augmented tools
from tools_augmented import (
    get_standard_sensitivity_libor_shift,
    get_annual_interest_expense_impact,
    convert_millions_to_ten_thousand_units,
    DB_PATH,
)

def compute_answer() -> str:
    """Derive the numeric answer for the question using the *augmented* tool set.

    Logical steps (all must be executed programmatically):
    1. Ask the domain-specific helper what LIBOR shift (in basis points) the
       company uses for its standard interest-expense sensitivity analysis.
    2. Query the database—via the appropriate abstraction—for the *annual*
       interest-expense impact *for fiscal-year 2009* corresponding to that
       LIBOR move.  The value comes back in **millions of USD**.
    3. Convert the amount from millions of dollars to the evaluation data-set’s
       unit of measure (tens of thousands of dollars).
    4. Return the result as a string (exact format required by the grader).
    """

    # 1️⃣  Retrieve the canonical LIBOR sensitivity magnitude (should be 100 bp)
    standard_shift_bp = get_standard_sensitivity_libor_shift()

    # 2️⃣  Obtain the impact on annual interest expense for FY 2009
    impact_millions = get_annual_interest_expense_impact(
        year=2009, shift_bp=standard_shift_bp
    )

    # 3️⃣  Convert to tens-of-thousands-of-dollars units
    answer_int = convert_millions_to_ten_thousand_units(impact_millions)

    # 4️⃣  Return as string
    return str(answer_int)


def main():
    parser = argparse.ArgumentParser(
        description="Compute the correct answer using the augmented tool set."
    )
    parser.add_argument(
        "--output", required=True, help="File path where the answer will be written"
    )
    args = parser.parse_args()

    # Safety: ensure DB is present (the evaluation harness is expected to run
    # the DB generator first, but a clear error helps during development).
    if not Path(DB_PATH).exists():
        raise FileNotFoundError(
            f"Augmented database not found at {DB_PATH}. Run synthetic_db_generator_augmented.py first."
        )

    answer = compute_answer()

    with open(args.output, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
