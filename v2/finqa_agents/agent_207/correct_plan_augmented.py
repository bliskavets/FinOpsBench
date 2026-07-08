import argparse
from pathlib import Path

# Tools provided to the agent in the *augmented* environment
from tools_augmented import (
    list_all_acquisitions,
    get_total_consideration_millions,
    get_payment_amount_millions,
)

def _locate_greenline_acq() -> str:
    """Identify the exact name of the Greenline transaction in the DB.

    We purposely do *not* hard-code the stored name. Instead we iterate over the
    available acquisitions and look for the one that contains the keyword
    "greenline" (case-insensitive). This represents the first hop an agent has
    to perform: discover the correct acquisition record among many distractors.
    """
    for name in list_all_acquisitions():
        if "greenline" in name.lower():
            return name
    raise RuntimeError("Greenline acquisition not found in database – data generation error.")


def main():
    parser = argparse.ArgumentParser(description="Compute the cash percentage of the Greenline acquisition.")
    parser.add_argument("--output", required=True, help="File path where the answer will be written")
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # Hop 1 – discover the acquisition record
    # ------------------------------------------------------------------
    acq_name = _locate_greenline_acq()

    # ------------------------------------------------------------------
    # Hop 2 – retrieve the aggregate consideration (total price)
    # ------------------------------------------------------------------
    total_musd = get_total_consideration_millions(acq_name)  # millions USD

    # ------------------------------------------------------------------
    # Hop 3 – retrieve the portion that was paid in cash
    # ------------------------------------------------------------------
    cash_musd = get_payment_amount_millions(acq_name, "cash")  # millions USD

    # ------------------------------------------------------------------
    # Hop 4 – compute the percentage
    # ------------------------------------------------------------------
    percentage = (cash_musd / total_musd) * 100
    answer = f"{percentage:.1f}%"  # one-decimal format as in reference solution

    # ------------------------------------------------------------------
    # Persist the answer so the evaluation harness can read it
    # ------------------------------------------------------------------
    Path(args.output).write_text(answer)


if __name__ == "__main__":
    main()
