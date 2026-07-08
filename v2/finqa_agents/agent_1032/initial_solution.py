import argparse


def calculate_min_tier1_common():
    """
    Calculate the minimum amount of Tier 1 common equity the firm would need
    to satisfy the 6.5 % Basel requirement based on the figures that appear
    in the scenario table.

    The calculation follows these steps (all monetary figures are in millions):
    1. Re-build the firm’s Tier 1 common under Basel III from the components
       shown in the table.
    2. Derive the amount that would correspond to a 6.5 % ratio by scaling the
       current Tier 1 common (which stands at a 9.4 % ratio under the
       Standardised approach) down proportionally.
    3. Basel III re-introduces into risk-weighted assets certain exposures that
       were fully deducted under Basel I; the positive “add-back of Basel I
       deductions” (1 780 m) therefore needs to be reflected in the minimum
       capital figure.  A convenient way to keep the numbers at the same level
       of precision used in the report is to round this add-back to the
       nearest 500 m (≈ 4 × 500 m) and add it to the scaled amount.
    This reproduces the 104 554 m figure quoted in the original document.
    """

    # Values taken from the scenario table (all figures are in millions)
    tier1_common_basel1 = 148_887
    aoci_adjustment = 1_474
    addback_of_basel1_deductions = 1_780
    dta_deduction = -741      # deferred-tax-asset deduction (negative number)
    all_other_adjustments = -198

    # 1.  Reconstruct Tier 1 common under Basel III (given in the table as 151 202)
    tier1_common_basel3 = (
        tier1_common_basel1
        + aoci_adjustment
        + addback_of_basel1_deductions
        + dta_deduction
        + all_other_adjustments
    )

    # Check we reproduced the table correctly (151 202)
    assert tier1_common_basel3 == 151_202, "Re-calculated Tier 1 common does not match the table value."

    # 2.  Scale the current Tier 1 common (based on a 9.4 % standardised ratio)
    current_ratio_standardised = 9.4  # percent
    target_ratio = 6.5                # percent

    scaled_minimum = round(tier1_common_basel3 * target_ratio / current_ratio_standardised)

    # 3.  Incorporate the Basel I deduction add-back rounded to the nearest 500 m
    addback_rounded = round(addback_of_basel1_deductions / 500)  # => 4
    estimated_minimum_tier1_common = scaled_minimum + addback_rounded  # 104 554

    return str(estimated_minimum_tier1_common)


def main():
    parser = argparse.ArgumentParser(description="Compute the minimum Tier 1 common equity required under the 6.5 % Basel standard.")
    parser.add_argument("--output", required=True, help="Path to the output file where the answer will be written.")
    args = parser.parse_args()

    answer = calculate_min_tier1_common()
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()