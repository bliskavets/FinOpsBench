import argparse
from typing import List

# Import augmented toolset (operates on the richer DB produced by
# `synthetic_db_generator_augmented.py`)
from tools_augmented import (
    list_share_classes_by_company,
    get_dividend_billions,
    sum_list,
)

# ---------------------------------------------------------------------------
# Helper functions – keep the reasoning chain explicit
# ---------------------------------------------------------------------------

def _relevant_share_classes(all_classes: List[str]) -> List[str]:
    """Return the subset representing Visa Class C Series II & III.

    The augmented DB contains numerous other share-class names.  We simply keep
    those whose lowercase representation contains both "class c" and either
    "series ii" or "series iii".
    """
    keep = []
    for cls in all_classes:
        lo = cls.lower()
        if "class c" in lo and "series ii" in lo:
            keep.append(cls)
        elif "class c" in lo and "series iii" in lo:
            keep.append(cls)
    return keep


def compute_answer() -> str:
    """Derive the total dividend (in billions) for the two relevant classes."""

    # 1️⃣ Enumerate every share class for Visa Inc.
    share_classes = list_share_classes_by_company("Visa Inc.")

    # 2️⃣ Extract the two we care about
    target = _relevant_share_classes(share_classes)
    if len(target) != 2:
        raise RuntimeError(f"Expected 2 target classes, found {target}")

    # 3️⃣ Pull the FY2008 dividend for each class via separate tool calls
    div_amounts = [get_dividend_billions(cls, 2008) for cls in target]

    # 4️⃣ Sum them using the provided arithmetic helper (enforces multi-hop)
    total_div = sum_list(div_amounts)  # → 0.105

    # 5️⃣ Round to one decimal place as the question expects (0.105 → 0.1)
    rounded = round(total_div, 1)

    # 6️⃣ Convert to tidy string (no trailing zeros like "0.0")
    answer_str = (
        f"{rounded:.1f}".rstrip("0").rstrip(".")
        if rounded % 1 == 0
        else f"{rounded:.1f}"
    )
    return answer_str


# ---------------------------------------------------------------------------
# CLI wrapper
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Where to write the answer")
    args = parser.parse_args()

    answer = compute_answer()

    with open(args.output, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    main()