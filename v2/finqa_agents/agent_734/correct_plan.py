import argparse
from typing import Dict

from tools import list_eurosport_brands, get_viewing_subscribers_by_brand


def gather_subscriber_counts() -> Dict[str, int]:
    """Collect subscriber numbers (in millions) for every Eurosport brand.

    Returns
    -------
    Dict[str, int]
        Mapping from brand name to its subscriber count in millions.
    """
    counts = {}
    for brand in list_eurosport_brands():
        subs = get_viewing_subscribers_by_brand(brand)
        if subs is None:
            # This should not happen, but we guard against it.
            raise ValueError(f"No subscriber data found for brand '{brand}'.")
        counts[brand] = subs
    return counts


def compute_percentage(counts: Dict[str, int], target_brand: str) -> str:
    """Compute percentage contribution of `target_brand`.

    Parameters
    ----------
    counts : Dict[str, int]
        Mapping of all brand subscriber counts.
    target_brand : str
        The brand whose share we want in percentage terms.

    Returns
    -------
    str
        Percentage string rounded to the nearest whole number with a '%' sign, e.g., '31%'.
    """
    target = counts.get(target_brand)
    if target is None:
        raise ValueError(f"Target brand '{target_brand}' not found in counts dictionary.")

    total = sum(counts.values())
    if total == 0:
        raise ZeroDivisionError("Total subscriber count is zero; cannot compute percentage.")

    percentage = (target / total) * 100
    return f"{round(percentage)}%"


def main(output_path: str):
    counts = gather_subscriber_counts()
    answer = compute_percentage(counts, "eurosport 2")

    with open(output_path, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Compute percentage of Eurosport 2 viewing subscribers.")
    parser.add_argument("--output", required=True, help="Path to file where the answer will be written.")
    args = parser.parse_args()

    main(args.output)