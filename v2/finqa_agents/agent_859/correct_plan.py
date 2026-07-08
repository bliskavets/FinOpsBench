import argparse

from tools import (
    get_containerboard_sales_volume,
    calculate_absolute_difference,
)


# ---------------------------------------------------------------------------
# Core logic – this **is** the “correct plan” the agent must eventually find
# ---------------------------------------------------------------------------

def solve() -> str:
    """Derive the tonnage decrease between 2002 and 2003.

    Steps (mirrors the multi-hop trajectory an agent is expected to follow):
      1. Fetch the 2003 containerboard sales volume (tons) via the dedicated
         DB abstraction.
      2. Fetch the 2002 volume the same way.
      3. Compute the absolute difference – this is the magnitude of the
         decrease we are asked for.
    """

    volume_2003 = get_containerboard_sales_volume(2003)
    volume_2002 = get_containerboard_sales_volume(2002)

    tonnage_drop = calculate_absolute_difference(volume_2003, volume_2002)
    return str(tonnage_drop)


# ---------------------------------------------------------------------------
# CLI entry-point -----------------------------------------------------------
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(description="Compute the correct answer for the containerboard tonnage question.")
    parser.add_argument("--output", required=True, help="File path where the answer string will be written.")
    args = parser.parse_args()

    answer = solve()

    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
