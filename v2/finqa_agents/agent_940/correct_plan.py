import argparse
from typing import Optional

# Import the high-level abstractions (tools) that were exposed in step 3.
from tools import (
    list_plan_categories,
    get_plan_security_counts,
    calculate_issued_portion,
)


# ----------------------------------------------------------------------------
# Helper – discover the exact category name we care about.
# ----------------------------------------------------------------------------

def _find_security_holder_approved_category() -> Optional[str]:
    """Return the equity-plan category that contains the words
    "approved by security holders" (case-insensitive). If none is found,
    return None.
    """
    for cat in list_plan_categories():
        if "approved by security holders" in cat.lower():
            return cat
    return None


# ----------------------------------------------------------------------------
# Main entry point
# ----------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(description="Compute the portion of securities already issued for the plan approved by security holders.")
    parser.add_argument("--output", required=True, help="Destination file to write the final answer")
    args = parser.parse_args()

    # 1️⃣  Identify the relevant equity-plan category.
    category = _find_security_holder_approved_category()
    if category is None:
        raise RuntimeError("Could not locate the required plan category in the database.")

    # 2️⃣  Retrieve the numerical counts via the provided abstraction.
    counts = get_plan_security_counts(category)
    issued = counts["issued"]
    remaining = counts["remaining"]

    # 3️⃣  Compute the portion using the dedicated calculation tool.
    answer = calculate_issued_portion(issued, remaining)

    # 4️⃣  Persist the answer so the evaluation harness can read it.
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
