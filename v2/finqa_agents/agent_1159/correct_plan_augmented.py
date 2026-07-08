import argparse
from pathlib import Path

from tools_augmented import (
    lookup_company_id,
    get_cumulative_return,
    get_baseline_investment,
    calc_percentage_change,
)


def main(output_path: str) -> None:
    """Compute the five-year cumulative percentage return (2009-2013 inclusive)
    for Edwards Lifesciences using the *augmented* toolset.

    Logical chain of calls (multi-hop):
      1. Convert the human name "Edwards Lifesciences" ➔ internal *company_id*
         (Tool: lookup_company_id).
      2. Retrieve the 2013 cumulative return figure for that *company_id*
         (Tool: get_cumulative_return).
      3. Retrieve the baseline investment amount (Tool: get_baseline_investment).
      4. Calculate the delta between end_value and baseline to obtain the
         cumulative percentage gain (Tool: calc_percentage_change).
      5. Format the answer with two decimals followed by a percent sign and
         persist it to *output_path*.
    """

    # Step 1 – company id resolution
    company_name = "Edwards Lifesciences"
    company_id = lookup_company_id(company_name)
    if company_id is None:
        raise RuntimeError(f"Company '{company_name}' not found in database")

    # Step 2 – 2013 cumulative return for Edwards Lifesciences
    year_of_interest = 2013
    ending_value = get_cumulative_return(company_id, year_of_interest)
    if ending_value is None:
        raise RuntimeError("Cumulative return for Edwards Lifesciences, 2013 not found")

    # Step 3 – baseline amount (assumed invested on 31-Dec-2008)
    baseline = get_baseline_investment()

    # Step 4 – percentage change relative to baseline
    cumulative_pct = calc_percentage_change(baseline, ending_value)

    # Step 5 – persist formatted answer
    answer_str = f"{cumulative_pct:.2f}%"
    Path(output_path).write_text(answer_str)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Compute answer using augmented tools")
    parser.add_argument("--output", required=True, help="File where the answer will be written")
    args = parser.parse_args()

    main(args.output)
