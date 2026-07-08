import argparse

from tools_augmented import (
    get_expected_volatility_ratio,
    compute_percentage_change,
    floor_to_one_decimal,
)


def main() -> None:
    """Compute the percentual increase in expected volatility between 2007 and 2008
    using ONLY the abstractions exposed in *tools_augmented.py*.
    The path purposely takes several distinct tool-hops so that any agent has to
    chain calls rather than obtain the answer in a single step.
    """
    parser = argparse.ArgumentParser(
        description="Derive percentual increase in expected volatility (2007→2008) via augmented tools",
    )
    parser.add_argument("--output", required=True, help="File where the answer string will be written")
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # 1. Retrieve the raw expected-volatility *ratios* for both years via
    #    the dedicated high-level wrapper (still requires metric resolution
    #    & joins inside the DB, forcing one indirection per call).
    # ------------------------------------------------------------------
    vol_2008 = get_expected_volatility_ratio(2008)  # e.g. 0.3845
    vol_2007 = get_expected_volatility_ratio(2007)  # e.g. 0.3677

    # ------------------------------------------------------------------
    # 2. Turn those raw ratios into a percentage *change* (second hop).
    # ------------------------------------------------------------------
    pct_change_value = compute_percentage_change(vol_2008, vol_2007)

    # ------------------------------------------------------------------
    # 3. Apply business-specific formatting rules: floor to one decimal
    #    and append the percent sign (third hop).
    # ------------------------------------------------------------------
    answer = floor_to_one_decimal(pct_change_value)  # → "4.5%"

    # ------------------------------------------------------------------
    # 4. Persist the result so the evaluation harness can validate it.
    # ------------------------------------------------------------------
    with open(args.output, "w", encoding="utf-8") as fh:
        fh.write(answer)


if __name__ == "__main__":  # pragma: no cover
    main()