import argparse

from tools_augmented import (
    list_all_commitment_types,
    get_total_commitment_amount,
    get_commitment_expiring_amount_for_year,
)


###############################################################################
# Utility helpers – the "reasoning" layer that stitches tool calls together
###############################################################################

def find_exact_commitment_name(target_substring: str) -> str:
    """Return the *exact* commitment name that contains *target_substring* (case-insensitive).

    We intentionally run through the full list of commitments (hop 1) instead of
    hard-coding the exact name, mimicking the search an agent would perform.
    """
    target_lower = target_substring.lower()
    for name in list_all_commitment_types():  # <-- TOOL: list_all_commitment_types
        if target_lower in name.lower():
            return name
    raise ValueError(f"No commitment category matching '{target_substring}' found.")


def compute_current_percentage(commitment_substring: str, current_year: int = 2013) -> str:
    """Compute the percentage of *commitment_substring* that is considered *current*.

    Steps (reflecting multi-hop tool usage):
      1) Identify the exact commitment name from the master list.
      2) Fetch the TOTAL amount for that commitment (TOOL 2).
      3) Fetch the amount expiring in the desired year (TOOL 3).
      4) Local arithmetic to convert to a whole-number percentage.
    """
    commitment_name = find_exact_commitment_name(commitment_substring)  # hop 1

    total_amount = get_total_commitment_amount(commitment_name)  # hop 2
    current_amount = get_commitment_expiring_amount_for_year(commitment_name, current_year)  # hop 3

    if total_amount == 0:
        return "0%"  # Defensive, though not expected for this dataset

    percent = round((current_amount / total_amount) * 100)
    return f"{percent}%"


###############################################################################
# Entry-point – replicate the behaviour expected by the evaluation harness
###############################################################################

def main():
    parser = argparse.ArgumentParser(
        description="Correct plan (augmented) for determining the portion of standby letters of credit that are current."
    )
    parser.add_argument("--output", required=True, help="Path to file where the final answer will be written.")
    args = parser.parse_args()

    answer = compute_current_percentage("standby letters of credit", current_year=2013)

    with open(args.output, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
