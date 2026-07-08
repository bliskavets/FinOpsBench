import argparse
from typing import List

# Import the high-level data-access helpers ("tools") that the agent will later use.
from tools import (
    list_available_msr_years,
    get_msr_fair_value,
    calculate_average,
)

# ---------------------------------------------------------------------------
# Core deterministic logic for obtaining the answer to the prompt
# ---------------------------------------------------------------------------

def _select_relevant_years(available_years: List[int]) -> List[int]:
    """Return the subset of years that are relevant for this question (2010 & 2011).

    The function is written generically: it inspects the set of available years
    and keeps whichever ones match the business logic for the query—in this
    case, exactly 2010 and 2011.  Doing it this way (instead of hard-coding the
    values directly into the calculation) demonstrates how an agent could
    reason about which years are needed.
    """
    target_years = {2010, 2011}
    return [y for y in available_years if y in target_years]


def main(output_path: str):
    # Step 1 – discover what MSR years the dataset even contains.
    years_in_db = list_available_msr_years()

    # Step 2 – pick the years we care about for this question.
    relevant_years = _select_relevant_years(years_in_db)
    if len(relevant_years) != 2:
        raise RuntimeError(
            "Could not locate both 2010 and 2011 MSR fair-value records in the database."
        )

    # Step 3 – pull the fair-value figures (in millions) for each relevant year.
    fair_values = [get_msr_fair_value(year) for year in relevant_years]

    # Step 4 – compute the arithmetic average and round to the nearest whole million.
    average_val = round(calculate_average(fair_values))

    # Step 5 – write the answer to the designated output file.
    with open(output_path, "w", encoding="utf-8") as f:
        f.write(str(average_val))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Derive the average MSR fair value for 2010 and 2011 using available tools."
    )
    parser.add_argument("--output", required=True, help="File path for writing the final answer.")
    args = parser.parse_args()

    main(args.output)
