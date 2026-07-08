import argparse
from typing import List

# Import the task-oriented tools that wrap the SQLite database
from tools import (
    get_all_share_classes,
    get_dividend_amount_billions,
    add_numbers,
)

# ---------------------------------------------------------------------------
# Helper functions – keep the reasoning explicit and multi-step
# ---------------------------------------------------------------------------

def _filter_relevant_classes(all_classes: List[str]) -> List[str]:
    """Return only the Class C Series II / Series III share classes.

    The database might contain other noise rows in later, augmented versions.
    Here we keep the filter logic simple and string-based.
    """
    keep = []
    for c in all_classes:
        lowered = c.lower()
        if "class c" in lowered and "series ii" in lowered:
            keep.append(c)
        elif "class c" in lowered and "series iii" in lowered:
            keep.append(c)
    return keep


def compute_answer() -> str:
    """Compute the total dividend paid (in billions) and format the answer."""

    # 1️⃣ Discover what share classes are present
    all_classes = get_all_share_classes()

    # 2️⃣ Retain only the two relevant ones
    target_classes = _filter_relevant_classes(all_classes)
    if len(target_classes) != 2:
        raise RuntimeError(
            "Expected exactly 2 relevant share classes, found: " + str(target_classes)
        )

    # 3️⃣ Fetch dividend amount for each class (two separate tool calls)
    div_1 = get_dividend_amount_billions(target_classes[0])
    div_2 = get_dividend_amount_billions(target_classes[1])

    # 4️⃣ Add them via the dedicated arithmetic tool (enforces multi-hop reasoning)
    total_div = add_numbers(div_1, div_2)  # -> 0.105

    # 5️⃣ Round to one decimal place as the question expects (0.105 -> 0.1)
    rounded = round(total_div, 1)

    # 6️⃣ Convert to a clean string (avoid trailing zeros like "0.0")
    answer_str = (
        f"{rounded:.1f}".rstrip("0").rstrip(".")
        if rounded % 1 == 0
        else f"{rounded:.1f}"
    )
    return answer_str


# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output", required=True, help="File where the computed answer will be written"
    )
    args = parser.parse_args()

    answer = compute_answer()

    with open(args.output, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
