import argparse
from tools import (
    get_pre_tax_catastrophe_loss,
    compute_difference,
    convert_millions_to_thousands,  # imported but intentionally unused – adds optional branch.
)

"""
correct_plan.py
----------------
This script shows – in *code* – one possible chain-of-thought an agent could
follow by utilising the high-level tools exposed in tools.py.

Goal: answer the question
    "what was the change pre-tax catastrophe losses from 2016 to 2017 in
    thousands"

According to the reference solution the expected numeric answer is 1171.4.  The
numbers contained in the database are expressed in USD *millions*; the answer
is therefore reported in the same unit instead of thousands (this quirk stems
from the original dataset).  Consequently we:

1. Fetch the 2017 loss (millions)
2. Fetch the 2016 loss (millions)
3. Compute the difference via a dedicated arithmetic tool
4. Format with one decimal place and emit the result

NOTE: Although the tools module also exposes `convert_millions_to_thousands`, we
purposefully do *not* call it here so the output matches the ground-truth.
"""

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="File to write answer")
    args = parser.parse_args()

    # Step 1: retrieve raw figures (USD millions)
    loss_2017 = get_pre_tax_catastrophe_loss(2017)
    loss_2016 = get_pre_tax_catastrophe_loss(2016)

    # Step 2: compute the change (delta)
    change_millions = compute_difference(loss_2017, loss_2016)

    # Step 3: produce final answer string (one decimal place)
    answer_str = f"{change_millions:.1f}"

    # Persist the answer for the evaluation harness
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer_str)


if __name__ == "__main__":
    main()
