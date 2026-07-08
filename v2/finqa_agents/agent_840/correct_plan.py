"""Correct plan implementation that leverages the public tools
from tools.py to obtain the final answer for the task:

    "What were total specific reserves in the ALLL in billions at
     December 31, 2014 and December 31, 2013 for the total TDR portfolio?"

The correct approach is:
1. Retrieve the 2014 specific reserve amount (in billions) using the
   database-backed tool `get_specific_reserve_billion`.
2. Retrieve the 2013 specific reserve amount (in billions) the same way.
3. Add those two numbers with `add_numbers` to obtain the combined total.
4. Format the combined total with `format_billion_number` so it matches the
   notation used in the source document (leading dot for numbers < 1).
5. Write that formatted answer to the file indicated by `--output`.

No hard-coded numeric constants representing the answer are used; all numeric
values are obtained via the tools that ultimately query the synthetic DB.
"""

import argparse
from pathlib import Path

# Import all public tools
from tools import (
    get_specific_reserve_billion,
    add_numbers,
    format_billion_number,
)

def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to store the final answer")
    args = parser.parse_args()

    # Step 1 & 2: obtain individual reserve amounts
    reserve_2014 = get_specific_reserve_billion(2014)
    reserve_2013 = get_specific_reserve_billion(2013)

    # Step 3: sum them
    combined_total = add_numbers(reserve_2014, reserve_2013)

    # Step 4: format the result for output
    formatted_answer = format_billion_number(combined_total)

    # Step 5: persist
    Path(args.output).write_text(formatted_answer, encoding="utf-8")


if __name__ == "__main__":
    main()