import sys
from pathlib import Path

from tools import (
    get_retirement_contribution,
    calculate_percentage_change,
)


def main(output_path: Path):
    """Compute percentage change in 401(k) contributions from 2001 to 2002."""
    contribution_2001 = get_retirement_contribution(2001)
    contribution_2002 = get_retirement_contribution(2002)

    pct_change = calculate_percentage_change(contribution_2001, contribution_2002)
    answer = f"{pct_change:.1f}%"  # round to one decimal place

    output_path.write_text(answer)


if __name__ == "__main__":
    # Retrieve --output argument (default to "answer.txt" if not provided)
    output_file = "answer.txt"
    if "--output" in sys.argv:
        try:
            output_file = sys.argv[sys.argv.index("--output") + 1]
        except (ValueError, IndexError):
            raise ValueError("--output flag provided without a valid path")

    main(Path(output_file))
