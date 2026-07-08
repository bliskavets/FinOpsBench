import argparse

from tools_augmented import (
    get_security_names_by_category,
    get_security_id,
    get_fair_value_by_security_id_and_year,
)


def _find_ars_security_name() -> str:
    """Search the list of fixed-income securities for the Auction-Rate Securities entry.

    The augmented tool layer does not expose a direct *get by name* function that also
    returns an ID *and* we purposely do not hard-code the canonical name here in order to
    mimic the discovery work an agent is expected to do.
    """
    fixed_income_names = get_security_names_by_category("Fixed Income")
    # In the synthetic DB generator, the exact label is "Auction-Rate Securities".
    # Perform a robust lookup that is case-insensitive and tolerant to minor spelling
    # differences around dashes / spaces so that the logic still works if the generator
    # gets tweaked later on.
    target_keywords = {"auction", "rate", "securities"}

    for name in fixed_income_names:
        normalized = name.replace("-", " ").lower()
        if target_keywords.issubset(set(normalized.split())):
            return name

    raise RuntimeError("Unable to locate the Auction-Rate Securities name in Fixed Income list.")


def main():
    parser = argparse.ArgumentParser(
        description="Compute the decrease in ARS fair value between 2008 and 2009 using the *augmented* tool layer."
    )
    parser.add_argument("--output", required=True, help="Path where the answer will be written.")
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # 1) Identify the canonical security name for Auction-Rate Securities
    # ------------------------------------------------------------------
    ars_name = _find_ars_security_name()

    # ------------------------------------------------------------------
    # 2) Translate that name into its internal numeric ID
    # ------------------------------------------------------------------
    ars_id = get_security_id(ars_name)

    # ------------------------------------------------------------------
    # 3) Retrieve the fair values for the two years of interest
    # ------------------------------------------------------------------
    fv_2008 = get_fair_value_by_security_id_and_year(ars_id, 2008)
    fv_2009 = get_fair_value_by_security_id_and_year(ars_id, 2009)

    # ------------------------------------------------------------------
    # 4) Compute the decrease (positive for a drop)
    # ------------------------------------------------------------------
    decrease = fv_2008 - fv_2009

    # Format the answer: strip trailing .0 if the number is integral
    answer_str = str(int(decrease)) if decrease.is_integer() else str(decrease)

    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer_str)


if __name__ == "__main__":
    main()