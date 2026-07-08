import argparse
from typing import Dict

from tools_augmented import (
    list_networks_by_brand,
    get_subscribers_for_year,
)


TARGET_BRAND = "Eurosport"
TARGET_NETWORK = "Eurosport 2"
YEAR_OF_INTEREST = 2016


def build_subscriber_map() -> Dict[str, int]:
    """Collect subscriber counts (in millions) for every network of the target brand.

    Returns
    -------
    Dict[str, int]
        Mapping from network name to its subscriber count for YEAR_OF_INTEREST.
    """
    networks = list_networks_by_brand(TARGET_BRAND)
    if not networks:
        raise ValueError(f"No networks found for brand '{TARGET_BRAND}'.")

    counts: Dict[str, int] = {}
    for net in networks:
        subs = get_subscribers_for_year(net, YEAR_OF_INTEREST)
        if subs is None:
            # Networks can exist without a 2016 record (noise rows). Ignore them safely.
            continue
        counts[net] = subs

    if TARGET_NETWORK not in counts:
        raise ValueError(
            f"Required network '{TARGET_NETWORK}' missing subscriber data for {YEAR_OF_INTEREST}."
        )

    return counts


def compute_percentage(counts: Dict[str, int], target_network: str) -> str:
    """Compute percentage share of target_network within total counts.

    Returns a percentage string rounded to the nearest integer with a trailing '%'.
    """
    total = sum(counts.values())
    if total == 0:
        raise ZeroDivisionError("Total subscriber count is zero; cannot compute percentage.")

    target_value = counts[target_network]
    pct = round((target_value / total) * 100)
    return f"{pct}%"


def main(output_path: str):
    counts = build_subscriber_map()
    answer = compute_percentage(counts, TARGET_NETWORK)

    with open(output_path, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Compute the percentage of Eurosport 2 viewing subscribers (augmented DB)."
    )
    parser.add_argument("--output", required=True, help="Path to output file for the answer.")
    args = parser.parse_args()

    main(args.output)
