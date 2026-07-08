import argparse

# Import the *augmented* tool-kit (works with the more complex DB schema)
from tools_augmented import (
    search_corporate_actions,
    get_share_change_by_action,
    get_financial_report,
)


def derive_answer() -> str:
    """Derive the percentage of shares outstanding represented by the
    Technoguide acquisition using only the public tools.

    Logical steps (multi-hop):
      1. Locate every corporate action whose description mentions
         "Technoguide" (keyword search).
      2. Retrieve the shares-outstanding delta tied to that action ID.
         – There should be exactly one, but we aggregate defensively in case
           the DB grows.
      3. Obtain the official Q4 (year-end) financial report for 2002 to get
         the total outstanding shares at that point in time.
      4. Compute the percentage and format with one decimal place followed by
         a percent sign, matching the ground-truth answer formatting.
    """

    # --- hop 1: search for the relevant corporate action ------------------
    matches = search_corporate_actions("Technoguide")
    if not matches:
        raise RuntimeError("No corporate action mentioning 'Technoguide' found.")

    # There *should* be exactly one match but we tolerate multiple and sum.
    total_delta = 0
    for action in matches:
        action_id = action["id"]
        # --- hop 2: fetch share delta for each matched action -------------
        delta = get_share_change_by_action(action_id)
        total_delta += delta

    if total_delta == 0:
        raise RuntimeError("Technoguide share delta came back as zero – DB issue?")

    # --- hop 3: fetch the denominator from the Q4 2002 financial report ----
    report = get_financial_report(2002, quarter=4)
    outstanding = report["outstanding_shares"]
    if outstanding == 0:
        raise RuntimeError("Outstanding share count is zero; cannot compute percentage.")

    # --- hop 4: compute & format ------------------------------------------
    percentage = total_delta / outstanding * 100
    return f"{round(percentage, 1)}%"


def main():
    parser = argparse.ArgumentParser(
        description="Compute the correct answer using the augmented tool-set.")
    parser.add_argument("--output", required=True, help="Path to write the answer.")
    args = parser.parse_args()

    answer = derive_answer()

    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
