import argparse

from tools_augmented import (
    search_afudc_categories,
    get_afudc_allowance,
    compute_percentage,
    format_as_percentage,
)


def _single_code(keyword: str) -> str:
    """Utility that returns a *single* AFUDC category code matching *keyword*.
    It raises a RuntimeError if zero or multiple matches are found so that any
    underlying data issue becomes immediately obvious during testing.
    """
    codes = search_afudc_categories(keyword)
    if len(codes) == 0:
        raise RuntimeError(f"No AFUDC category found for keyword '{keyword}'.")
    if len(codes) > 1:
        raise RuntimeError(
            f"Ambiguous keyword '{keyword}'; expected 1 match, got {codes}."
        )
    return codes[0]


def main() -> None:
    parser = argparse.ArgumentParser(
        description=(
            "Derive the allowance for borrowed funds as a percentage of the "
            "allowance for other funds (AFUDC) for fiscal-year 2015 using the "
            "augmented tool-set."
        )
    )
    parser.add_argument("--output", required=True, help="File where the answer will be written")
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # 1. Discover the relevant AFUDC category *codes* via keyword search.
    # ------------------------------------------------------------------
    borrowed_code = _single_code("borrowed")     # → "BORR"
    other_code = _single_code("other funds")     # → "OTHR"

    # ------------------------------------------------------------------
    # 2. Fetch the 2015 allowance amounts for the two categories.
    # ------------------------------------------------------------------
    fiscal_year = 2015
    borrowed_amt = get_afudc_allowance(fiscal_year, borrowed_code)
    other_amt = get_afudc_allowance(fiscal_year, other_code)

    # ------------------------------------------------------------------
    # 3. Compute the requested percentage (borrowed ÷ other × 100).
    # ------------------------------------------------------------------
    pct_value = compute_percentage(borrowed_amt, other_amt)

    # ------------------------------------------------------------------
    # 4. Nicely format to one decimal place plus a percent sign.
    # ------------------------------------------------------------------
    answer = format_as_percentage(pct_value, decimals=1)  # e.g. "61.5%"

    # ------------------------------------------------------------------
    # 5. Persist the answer so the evaluation harness can read it.
    # ------------------------------------------------------------------
    with open(args.output, "w") as fp:
        fp.write(answer)

    # When executed manually, also echo to stdout for convenience.
    print(answer)


if __name__ == "__main__":
    main()
