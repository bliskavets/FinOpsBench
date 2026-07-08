import argparse
from tools_augmented import (
    list_years_in_range,
    get_year_end_balance,
    convert_amount,
)


def main() -> None:
    """Deterministic reference implementation that solves the task using the
    AUGMENTED tool-set while being robust to the underlying DB schema.  We no
    longer depend on the optional *balance_type* column.  Instead we infer a
    “receivable” whenever the stored amount is strictly positive.
    """

    parser = argparse.ArgumentParser(
        description="Reference solution that uses the AUGMENTED tool-set without any LLMs."
    )
    parser.add_argument("--output", required=True, help="Path to the file where the answer will be written")
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # 1️⃣   Enumerate all fiscal years in the target range (2008-2011).
    # ------------------------------------------------------------------
    years = list_years_in_range(2008, 2011)

    # ------------------------------------------------------------------
    # 2️⃣   Fetch the raw balances (in thousands) for every year and keep
    #       only the *positive* ones (i.e. receivables).
    # ------------------------------------------------------------------
    receivable_thousands = []
    for yr in years:
        amt = get_year_end_balance(yr)  # still in *thousands*
        if amt > 0:  # infer “receivable” purely from sign — works regardless of schema
            receivable_thousands.append(amt)

    # ------------------------------------------------------------------
    # 3️⃣   Convert each receivable amount from thousands → millions to add
    #       an extra hop, then sum, and finally convert the aggregate back
    #       to thousands so that it matches the evaluation’s expected unit.
    # ------------------------------------------------------------------
    receivable_millions = [convert_amount(amt, "thousand", "million") for amt in receivable_thousands]
    total_millions = sum(receivable_millions)

    total_thousands = round(convert_amount(total_millions, "million", "thousand"))

    # ------------------------------------------------------------------
    # 4️⃣   Persist the answer.
    # ------------------------------------------------------------------
    with open(args.output, "w") as f:
        f.write(str(total_thousands))


if __name__ == "__main__":
    main()
