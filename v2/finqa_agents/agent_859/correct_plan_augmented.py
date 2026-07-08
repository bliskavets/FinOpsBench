import argparse

from tools_augmented import (
    get_segment_id,
    get_year_id,
    get_containerboard_volume,
    calculate_absolute_difference,
)


# ---------------------------------------------------------------------------
# High-level deterministic solution that mirrors the intended multi-hop route
# an autonomous agent is expected to discover when using the augmented tools.
# ---------------------------------------------------------------------------

TARGET_SEGMENT = "external domestic and export customers"
YEAR_A = 2003  # most recent year
YEAR_B = 2002  # comparison baseline


def solve() -> str:
    """Return the absolute tonnage decrease between YEAR_B and YEAR_A."""

    # Step 1: translate natural-language segment name into the surrogate key
    segment_id = get_segment_id(TARGET_SEGMENT)

    # Step 2: fetch surrogate keys for the two fiscal years
    year_id_a = get_year_id(YEAR_A)
    year_id_b = get_year_id(YEAR_B)

    # Step 3: retrieve the containerboard volumes for each (year, segment)
    volume_a = get_containerboard_volume(year_id_a, segment_id)
    volume_b = get_containerboard_volume(year_id_b, segment_id)

    # Step 4: compute the magnitude of the decrease
    difference = calculate_absolute_difference(volume_a, volume_b)

    return str(difference)


# ---------------------------------------------------------------------------
# CLI entry-point ------------------------------------------------------------
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(
        description="Compute the correct answer for the containerboard tonnage question (augmented DB)."
    )
    parser.add_argument("--output", required=True, help="Destination file to write the answer string.")
    args = parser.parse_args()

    answer = solve()

    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
