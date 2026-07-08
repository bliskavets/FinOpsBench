"""Correct plan (augmented environment)

This script solves the task using ONLY the public tools from
`tools_augmented.py`, which sit on top of the larger, noisier database
created by `synthetic_db_generator_augmented.py`.

Target question (paraphrased):
    "What were TOTAL specific reserves in the ALLL (in billions) at
     December-31 2014 AND December-31 2013 for the total TDR portfolio?"

Required high-level steps (multi-hop):
1. Look up the internal *year_id* for each calendar year (2014 & 2013).
2. Obtain the *reserve_type_id* for the category "specific" reserves.
3. For each (year_id, reserve_type_id) pair fetch the amount (stored in
   *millions* of USD).
4. Convert each amount from millions → billions.
5. Add the two billion figures.
6. Format the result so that a leading zero is dropped when < 1 (e.g.,
   0.9 → ".9"), matching the answer style expected by the evaluation.
7. Persist the answer to the path provided via `--output`.

No numeric constants representing the answer appear in this file; all
values are obtained via the tools that query the database.
"""

from __future__ import annotations

import argparse
from pathlib import Path

# Import only the tools we need
from tools_augmented import (
    get_year_id,
    get_reserve_type_id,
    get_reserve_amount_million,
    million_to_billion,
    add_numbers,
    format_billion_number,
)


def fetch_specific_reserve_billion(calendar_year: int) -> float:
    """Helper that encapsulates the full path from *calendar_year* to a
    specific-reserve amount expressed in *billions* of USD.
    """
    year_id = get_year_id(calendar_year)
    reserve_type_id = get_reserve_type_id("specific")
    amount_million = get_reserve_amount_million(year_id, reserve_type_id)
    amount_billion = million_to_billion(amount_million)
    return amount_billion


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Where to write the final answer")
    args = parser.parse_args()

    # Fetch each year's figure (multi-hop through helper)
    reserve_2014 = fetch_specific_reserve_billion(2014)
    reserve_2013 = fetch_specific_reserve_billion(2013)

    # Combine and format
    combined_total = add_numbers(reserve_2014, reserve_2013)
    formatted_answer = format_billion_number(combined_total)

    # Persist
    Path(args.output).write_text(formatted_answer, encoding="utf-8")


if __name__ == "__main__":
    main()
