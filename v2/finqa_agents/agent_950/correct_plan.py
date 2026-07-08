import argparse
from pathlib import Path

# All high-level database access helpers live in tools.py.
from tools import compute_ratio


def main():
    """Compute the ratio of shares *granted* to shares *vested* for 2007.

    The information is retrieved indirectly through the helper tools that
    read the synthetic SQLite database.  No hard-coded numeric constants are
    used – all values come from the DB via the tools layer.
    """

    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output", required=True, help="Path to a file where the answer will be written"
    )
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # 1) Obtain the raw ratio using the abstract tool layer.
    # ------------------------------------------------------------------
    raw_ratio = compute_ratio("granted", "vested")  # float

    # ------------------------------------------------------------------
    # 2) Round according to the expected presentation (two decimals).
    # ------------------------------------------------------------------
    ratio_rounded = round(raw_ratio + 1e-9, 2)  # tiny epsilon to avoid 16.649999 issues

    # Strip any leading zero only when the value is >= 1 (keeps "0.xx" intact).
    answer_str = (
        f"{ratio_rounded:.2f}".lstrip("0") if ratio_rounded >= 1 else f"{ratio_rounded:.2f}"
    )

    # ------------------------------------------------------------------
    # 3) Persist the answer for the evaluator.
    # ------------------------------------------------------------------
    out_path = Path(args.output)
    out_path.write_text(answer_str, encoding="utf-8")


if __name__ == "__main__":
    main()