import argparse

from tools_augmented import (
    find_company_id,
    list_award_programs,
    list_grants,
    get_valuation,
    calculate_dollar_value,
    convert_to_millions,
)

def compute_everest_2015_granted_value_millions() -> float:
    """Compute total value of Everest Re's 2015 PSU grants in *millions* USD.

    Steps (mirrors a plausible agent trajectory):
        1. Identify the company id for "Everest Re Group, Ltd.".
        2. Fetch all PSU award-programs for that company.
        3. Within those programs, locate grants whose *grant_year* == 2015.
        4. For each matching grant, obtain the Grant-Date fair value per share.
        5. Multiply shares × fair_value_per_share and aggregate across grants.
        6. Convert aggregate USD amount to millions, rounded to 1 decimal place.
    """

    # ------------------------------------------------------------------
    # 1. Company lookup
    # ------------------------------------------------------------------
    company_name = "Everest Re Group, Ltd."
    cid = find_company_id(company_name)
    if cid is None:
        raise ValueError(f"Company not found: {company_name}")

    # ------------------------------------------------------------------
    # 2. Award-program discovery (filter to PSU only)
    # ------------------------------------------------------------------
    programs = list_award_programs(company_id=cid, award_type="PSU")

    # ------------------------------------------------------------------
    # 3. Pull 2015 grants from each program
    # ------------------------------------------------------------------
    target_year = 2015
    grant_records = []
    for prg in programs:
        grants_2015 = list_grants(program_id=prg["program_id"], grant_year=target_year)
        grant_records.extend(grants_2015)

    if not grant_records:
        raise ValueError(f"No PSU grants found for {company_name} in {target_year}.")

    # ------------------------------------------------------------------
    # 4.–5. Per-grant valuation & aggregation
    # ------------------------------------------------------------------
    total_usd = 0.0
    for gr in grant_records:
        shares = gr["shares_granted"]
        fv = get_valuation(grant_id=gr["grant_id"], valuation_type="GrantDate")
        if fv is None:
            raise ValueError(
                f"No GrantDate valuation for grant_id={gr['grant_id']} (year {target_year})."
            )
        total_usd += calculate_dollar_value(shares, fv)

    # ------------------------------------------------------------------
    # 6. Convert to millions and return
    # ------------------------------------------------------------------
    return convert_to_millions(total_usd, decimals=1)


def main():
    parser = argparse.ArgumentParser(
        description="Correct plan using augmented tools to compute answer.")
    parser.add_argument("--output", required=True, help="File to write answer string.")
    args = parser.parse_args()

    answer_millions = compute_everest_2015_granted_value_millions()

    with open(args.output, "w", encoding="utf-8") as f:
        # write as simple number representation, e.g.  "1.9"
        f.write(str(answer_millions))


if __name__ == "__main__":
    main()
