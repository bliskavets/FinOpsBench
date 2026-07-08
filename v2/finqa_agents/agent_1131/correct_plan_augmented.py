import argparse
from tools_augmented import (
    get_company_id,
    get_investment_type_id,
    get_investment_amount,
    calculate_ratio,
)

"""
correct_plan_augmented.py
-------------------------
Deterministic, minimal chain-of-thought implementation that reaches the final
answer (ratio of ETBH's 2013 to 2012 FHLB-stock investment) exclusively via the
public tools provided in *tools_augmented.py*.

Logical trajectory
==================
1. Look-up the primary-key id for the company "ETBH".
2. Look-up the primary-key id for the investment type "FHLB stock".
3. Fetch the 2013 amount using get_investment_amount().
4. Fetch the 2012 amount using the same tool.
5. Compute the ratio with calculate_ratio().
6. Format to two decimal places (scenario answers are generally rounded to two
   decimals) and persist to the path supplied via --output.

Important: no direct SQL, no hidden constants – 100 % tool usage.
"""

def main():
    parser = argparse.ArgumentParser(description="Compute required ratio via augmented toolset")
    parser.add_argument("--output", required=True, help="File path to write the final answer")
    args = parser.parse_args()

    # Step 1 & 2: resolve ids
    etbh_id = get_company_id("ETBH")
    fhlb_type_id = get_investment_type_id("FHLB stock")

    # Step 3 & 4: retrieve numeric data for 2013 and 2012
    inv_2013 = get_investment_amount(etbh_id, fhlb_type_id, 2013)
    inv_2012 = get_investment_amount(etbh_id, fhlb_type_id, 2012)

    # Step 5: ratio (2013 / 2012)
    ratio = calculate_ratio(inv_2013, inv_2012)

    # Step 6: two-decimal formatting to match expected answer schema
    answer_str = f"{ratio:.2f}"

    with open(args.output, "w") as f:
        f.write(answer_str)


if __name__ == "__main__":
    main()
