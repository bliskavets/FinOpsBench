import argparse
from typing import List

import tools_augmented as tools

"""correct_plan_augmented.py
--------------------------------
This script demonstrates a *reference* multi-hop reasoning trajectory that
relies solely on the public functions exposed in tools_augmented.py to obtain
and compute the answer to the question:

    "What is the difference between the average and the 2014's operating margin?"

It purposefully avoids any hard-coded numeric constants – every value is pulled
from the augmented SQLite database via the sanctioned tool layer.  The steps are
as follows:

1. Discover fiscal years that are eligible for analysis (this automatically
   excludes distractor years such as 2011 and 2015).
2. For each eligible year fetch the yearly operating-margin metric (metric_code
   = 'OPMARGIN').
3. Compute the arithmetic mean of those margins.
4. Obtain the 2014 operating-margin again (redundant but model-friendly).
5. Calculate the absolute difference |2014 margin − average|, rounded to two
   decimals.
6. Convert the numeric result to a percentage string such as "0.87%".
"""


METRIC_CODE = "OPMARGIN"
YEAR_OF_INTEREST = 2014


def main() -> str:
    # 1. Identify the fiscal years we should consider (analysis_only=True hides distractors)
    analysis_years: List[int] = tools.list_fiscal_years(analysis_only=True, descending=False)
    if YEAR_OF_INTEREST not in analysis_years:
        raise RuntimeError(
            f"Year {YEAR_OF_INTEREST} not found among analysis-eligible years: {analysis_years}"
        )

    # 2. Retrieve operating margins for every analysis year
    margins: List[float] = [
        tools.fetch_metric_value(year, METRIC_CODE) for year in analysis_years
    ]

    # 3. Compute the average margin
    average_margin: float = tools.calculate_average(margins)

    # 4. Operating margin for the specific year (2014)
    margin_2014: float = tools.fetch_metric_value(YEAR_OF_INTEREST, METRIC_CODE)

    # 5. Absolute difference rounded to 2 decimals
    diff_value: float = tools.absolute_difference(margin_2014, average_margin, decimals=2)

    # 6. Human-readable formatting
    final_answer: str = tools.format_percentage(diff_value)
    return final_answer


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="File path to write the final answer.")
    args = parser.parse_args()

    answer_str = main()

    with open(args.output, "w", encoding="utf-8") as f_out:
        f_out.write(answer_str)
