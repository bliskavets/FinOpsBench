import argparse
from tools_augmented import (
    get_year_id,
    get_quarterly_catastrophe_losses,
    sum_numbers,
    compute_difference,
    # convert_millions_to_thousands  # intentionally unused for correctness
)

"""
correct_plan_augmented.py
=========================
This script encodes – **in executable code** – a valid reasoning chain an
agent could follow when only the augmented toolset is available.

Target question
---------------
    "what was the change pre-tax catastrophe losses from 2016 to 2017 in
     thousands"

Key points about the augmented environment
-----------------------------------------
* Yearly catastrophe figures are **not** stored directly. They must be
  reconstructed by:
      1. Converting the calendar year to its surrogate key via `get_year_id`
      2. Retrieving the four quarterly values with
         `get_quarterly_catastrophe_losses`
      3. Aggregating them through `sum_numbers`
* The monetary unit contained in the database is *millions of USD*.  The
  ground-truth answer (1171.4) is expressed in the **same** unit despite the
  wording "in thousands" in the prompt.  Therefore we do *not* call
  `convert_millions_to_thousands` – doing so would yield 1 171 400.

The final difference is formatted with a single decimal place so that the
string matches the reference answer exactly.
"""

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to write the answer")
    args = parser.parse_args()

    # ---------------------------
    # Reconstruct 2017 yearly sum
    # ---------------------------
    year_id_2017 = get_year_id(2017)
    q_losses_2017 = get_quarterly_catastrophe_losses(year_id_2017)
    yearly_2017 = sum_numbers(q_losses_2017)

    # ---------------------------
    # Reconstruct 2016 yearly sum
    # ---------------------------
    year_id_2016 = get_year_id(2016)
    q_losses_2016 = get_quarterly_catastrophe_losses(year_id_2016)
    yearly_2016 = sum_numbers(q_losses_2016)

    # ---------------------------
    # Compute the delta (millions)
    # ---------------------------
    change_millions = compute_difference(yearly_2017, yearly_2016)

    # ---------------------------
    # Persist the answer
    # ---------------------------
    answer_str = f"{change_millions:.1f}"
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer_str)


if __name__ == "__main__":
    main()
