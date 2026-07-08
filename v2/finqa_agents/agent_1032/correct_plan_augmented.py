import argparse
from tools_augmented import (
    get_capital_component_amount,
    get_ratio,
    get_minimum_regulatory_ratio,
)


# ---------------------------------------------------------------------------
# Logic to obtain the answer step-by-step *via the augmented tool-set*
# ---------------------------------------------------------------------------

def compute_minimum_tier1_common(year: int = 2013) -> str:
    """Return the minimum Tier-1 common equity (in *millions* of USD) that the
    firm would need to satisfy the Basel III **6.5 % CET1/Tier-1-Common**
    requirement.

    The calculation uses only information retrievable through the public
    *tools_augmented* API and proceeds in three hops:

    1.  Obtain the *reported* Tier-1-Common amount under Basel III for the
        chosen fiscal year – exposed as a single capital component named
        ``Tier1Common_Basel3_Total``.
    2.  Fetch the *current* Tier-1-Common ratio (Basel III *Standardised*
        approach) for the same year.
    3.  Fetch the *minimum regulatory* Tier-1-Common ratio (6.5 %) defined by
        the Basel III “well-capitalised” standard.

    The minimum capital required is a simple scale-down proportion:

        minimum_amount = reported_amount × min_ratio / current_ratio

    The database stores all monetary values in whole millions, so the result
    is rounded to the nearest integer.  The expected output for 2013 is
    ``"104554"`` (i.e. USD 104.554 bn).
    """

    # 1) Reported Tier-1-Common amount (in millions)
    tier1_common_mn = get_capital_component_amount(year, "Tier1Common_Basel3_Total")

    # 2) Current Tier-1-Common ratio (percent) under the Standardised approach
    current_ratio_pct = get_ratio(year, "Basel3_Standardised", "Tier1Common")

    # 3) Minimum regulatory CET1 ratio (percent)
    minimum_ratio_pct = get_minimum_regulatory_ratio("Tier1Common")

    # 4) Scale the amount proportionally and round to whole millions
    minimum_required_mn = round(tier1_common_mn * minimum_ratio_pct / current_ratio_pct)

    return str(minimum_required_mn)


def main():
    parser = argparse.ArgumentParser(
        description="Compute the minimum Tier-1 common equity required under the Basel III 6.5 % standard (augmented environment)."
    )
    parser.add_argument("--output", required=True, help="Path to write the answer.")
    args = parser.parse_args()

    answer = compute_minimum_tier1_common()

    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()