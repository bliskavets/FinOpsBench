import argparse
import os

# Import the *module* first so that we can patch its global DB_PATH
import tools  # noqa: E402 – import first so we can monkey-patch the path prior to use
from tools import get_reorg_item_amount, get_total_reorg_amount  # noqa: E402


def _patch_db_path() -> None:
    """Ensure the sqlite file is located correctly regardless of the CWD.

    The evaluation harness may execute this script from a directory that is
    *not* the project root.  The original implementation of `tools._connect()`
    used a relative path ("synthetic_finance.db"), which breaks when the
    current working directory differs.  We therefore convert the path to an
    *absolute* one that is anchored to this script’s folder.
    """

    script_dir = os.path.dirname(os.path.abspath(__file__))
    abs_db_path = os.path.join(script_dir, "synthetic_finance.db")

    # Monkey-patch the global constant used by tools._connect().  Because the
    # function reads `tools.DB_PATH` *at call time*, updating the variable here
    # is sufficient and requires no further changes inside the tools module.
    tools.DB_PATH = abs_db_path


def main():
    parser = argparse.ArgumentParser(description="Compute the percentage share of the labour-related deemed claim in 2013.")
    parser.add_argument("--output", required=True, help="File where the answer will be written")
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # Safety patch – make sure the database file is locatable.
    # ------------------------------------------------------------------
    _patch_db_path()

    # ------------------------------------------------------------------
    # 1️⃣  Retrieve the relevant amounts from the database via the tools
    # ------------------------------------------------------------------
    labor_deemed_claim_2013 = get_reorg_item_amount(
        item_name="labor-related deemed claim",
        fiscal_year=2013,
    )

    total_reorg_2013 = get_total_reorg_amount(fiscal_year=2013)

    # ------------------------------------------------------------------
    # 2️⃣  Compute the percentage and format to one decimal place
    # ------------------------------------------------------------------
    percentage = (labor_deemed_claim_2013 / total_reorg_2013) * 100.0
    answer = f"{percentage:.1f}%"  # e.g. "65.3%"

    # ------------------------------------------------------------------
    # 3️⃣  Persist the answer so that the evaluation harness can pick it up
    # ------------------------------------------------------------------
    with open(args.output, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
