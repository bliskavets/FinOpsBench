import argparse
from tools_augmented import (
    search_instruments,
    get_year_end_balance,
    convert_amount,
    compute_percentage_change,
)


def pick_exact_instrument(keyword: str, desideratum: str = "Commercial Paper") -> str:
    """From the list returned by *search_instruments* pick the canonical name.

    Parameters
    ----------
    keyword : str
        The keyword that will be fed into ``search_instruments``.
    desideratum : str, default "Commercial Paper"
        The exact instrument we ultimately want.  The helper is defensive: it
        verifies that the search result indeed contains *desideratum* and
        returns it, otherwise it errors – this guards against schema changes.
    """
    matches = search_instruments(keyword)
    if desideratum not in matches:
        raise ValueError(
            f"Expected instrument '{desideratum}' not found in search results: {matches}"
        )
    return desideratum


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to write the final answer")
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # 1. Discover the canonical instrument name via fuzzy search.
    # ------------------------------------------------------------------
    instrument = pick_exact_instrument("commercial paper")

    # ------------------------------------------------------------------
    # 2. Fetch year-end balances for 2007 and 2008 (amount + unit each).
    # ------------------------------------------------------------------
    amt_2007, unit_2007 = get_year_end_balance(instrument, 2007)
    amt_2008, unit_2008 = get_year_end_balance(instrument, 2008)

    # ------------------------------------------------------------------
    # 3. Normalise to a common unit (billions) so that arithmetic is valid.
    # ------------------------------------------------------------------
    val_2007_bil = convert_amount(amt_2007, unit_2007, to_unit="billion")
    val_2008_bil = convert_amount(amt_2008, unit_2008, to_unit="billion")

    # ------------------------------------------------------------------
    # 4. Compute the percentage change and format as requested.
    # ------------------------------------------------------------------
    pct_change = compute_percentage_change(val_2008_bil, val_2007_bil)
    answer = f"{round(pct_change, 1)}%"

    # ------------------------------------------------------------------
    # 5. Persist for the evaluation harness.
    # ------------------------------------------------------------------
    with open(args.output, "w") as fh:
        fh.write(answer)


if __name__ == "__main__":
    main()
