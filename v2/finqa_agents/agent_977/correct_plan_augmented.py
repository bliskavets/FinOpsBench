import argparse

from tools_augmented import (
    list_companies,
    find_company_id,
    list_award_types,
    get_award_type_id,
    get_grant_fair_values,
    calculate_average,
    calculate_percent_change,
)


def pick_target_company() -> str:
    """In the scenario, the narrative refers to the reporting entity itself –
    we inserted it into the DB as «ACME Corp».  To keep the logic generic, we
    pick the company that *is not* the obvious noise company ("Global Fakes Inc").
    A real agent would discover this via the description, but here we derive it
    programmatically so that the script remains self-contained.
    """
    companies = list_companies()
    # There are only two companies in the synthetic DB; pick the one whose name
    # contains "ACME" (case-insensitive).  Fallback to the first one.
    for name in companies:
        if "acme" in name.lower():
            return name
    return companies[0]


def pick_award_type() -> str:
    """Return the textual name for the RSU award type."""
    for atype in list_award_types():
        if atype.lower() == "rsu":
            return atype
    # Should never happen – the generator always inserts RSU.
    raise RuntimeError("RSU award type not found in DB")


def main(output_path: str):
    # ---------------------------------------------------------------------
    # 1. Identify the relevant company and award type IDs.
    # ---------------------------------------------------------------------
    company_name = pick_target_company()
    award_type_name = pick_award_type()

    company_id = find_company_id(company_name)
    award_type_id = get_award_type_id(award_type_name)

    # ---------------------------------------------------------------------
    # 2. Gather grant-level fair-value figures for the two years of interest.
    # ---------------------------------------------------------------------
    fv_2016 = get_grant_fair_values(company_id, award_type_id, 2016, include_cancelled=False)
    fv_2017 = get_grant_fair_values(company_id, award_type_id, 2017, include_cancelled=False)

    avg_2016 = calculate_average(fv_2016)
    avg_2017 = calculate_average(fv_2017)

    # ---------------------------------------------------------------------
    # 3. Compute the percentage change (2016 → 2017) and format.
    # ---------------------------------------------------------------------
    pct_change = calculate_percent_change(avg_2016, avg_2017)
    answer = f"{pct_change:.1f}%"

    # ---------------------------------------------------------------------
    # 4. Persist the answer.
    # ---------------------------------------------------------------------
    with open(output_path, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Compute percent change in RSU fair-values from 2016 to 2017 using augmented tools.")
    parser.add_argument("--output", required=True, help="File where the answer will be written.")
    args = parser.parse_args()

    main(args.output)
