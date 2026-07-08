import argparse

from tools_augmented import (
    get_period_id,
    get_valuation_movement,
    get_valuation_balance,
)


# -----------------------------------------------------------------------------
# Helper – percentage formatting ------------------------------------------------
# -----------------------------------------------------------------------------

def format_percentage(numerator: int, denominator: int) -> str:
    """Return `numerator / denominator` as a string with one-decimal % sign."""
    pct = numerator / denominator * 100.0  # keeps the sign (negative expected)
    return f"{round(pct, 1):.1f}%"


# -----------------------------------------------------------------------------
# Main routine -----------------------------------------------------------------
# -----------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(
        description=(
            "Compute the 2014 ratio of the decrease in tax positions "
            "to the year-end balance using the AUGMENTED tool set."
        )
    )
    parser.add_argument("--output", required=True, help="File to write the answer")
    args = parser.parse_args()

    # 1️⃣  Map calendar year → internal period_id
    period_id = get_period_id(2014)

    # 2️⃣  Fetch the specific numeric pieces through separate tools
    decrease_amt = get_valuation_movement(period_id, "decrease")
    end_balance = get_valuation_balance(period_id, "end_balance")

    # 3️⃣  Final arithmetic (keeps negative sign) -----------------------------
    answer = format_percentage(decrease_amt, end_balance)

    # 4️⃣  Persist for downstream evaluation
    with open(args.output, "w") as f_out:
        f_out.write(answer)

    # Helpful when run manually
    print(answer)


if __name__ == "__main__":
    main()
