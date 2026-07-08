import sys
from pathlib import Path

from tools import get_lending_commitment_amount, compute_growth_rate


def main():
    """Compute the growth rate of Goldman Sachs' held-for-investment lending
    commitments from 2017 to 2018 using the exposed tools and write the answer
    to the file supplied via --output.
    """

    # ------------------------------------------------------------------
    # 1. Gather the required raw figures (in millions USD) via the tools.
    # ------------------------------------------------------------------
    amount_2018 = get_lending_commitment_amount("held for investment", 2018)
    amount_2017 = get_lending_commitment_amount("held for investment", 2017)

    # ------------------------------------------------------------------
    # 2. Compute the year-over-year growth (2017 → 2018).
    # ------------------------------------------------------------------
    answer = compute_growth_rate(current_amount=amount_2018, previous_amount=amount_2017)

    # ------------------------------------------------------------------
    # 3. Persist the answer so the grader can read it.
    # ------------------------------------------------------------------
    try:
        output_idx = sys.argv.index("--output") + 1
        output_path = Path(sys.argv[output_idx])
    except (ValueError, IndexError):
        print("Error: --output argument is required", file=sys.stderr)
        sys.exit(1)

    output_path.write_text(answer, encoding="utf-8")


if __name__ == "__main__":
    main()
