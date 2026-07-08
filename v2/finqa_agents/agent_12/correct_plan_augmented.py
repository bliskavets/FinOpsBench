import argparse
import os

# ---------------------------------------------------------------------------
# Import augmented tools early so we can monkey-patch DB_PATH if necessary
# ---------------------------------------------------------------------------
import tools_augmented  # noqa: E402 – imported first on purpose
from tools_augmented import (
    find_category_id,
    get_category_total_by_id,
    find_line_item_id,
    get_item_amount_by_id,
)

###############################################################################
# Helper – locate the SQLite database in a *robust* manner                   #
###############################################################################

def _ensure_db_path() -> None:
    """Make sure `tools_augmented.DB_PATH` points at an *existing* SQLite file.

    The evaluation harness typically creates the database via
    `synthetic_db_generator_augmented.py` *before* invoking this script.  The
    creation script is executed from the *current working directory* (CWD), so
    the database usually lives at `./synthetic_finance.db`.

    During earlier iterations we *forced* the path to be relative to this
    script’s folder, which broke when the DB was created elsewhere.  We now
    follow this strategy:

    1.  If an environment variable `SYNTHETIC_DB_PATH` is defined and points
        to an existing file, use that.
    2.  Else, if a file named `synthetic_finance.db` exists in the CWD, keep
        the original value (which is relative to the CWD) and we are done.
    3.  Else, if the same file exists *next to this script*, patch the path to
        that absolute location.
    4.  Otherwise we leave the path untouched – a subsequent database access
        will raise a clear exception.
    """

    # 1️⃣  Environment variable override (mostly for debugging)
    env_path = os.getenv("SYNTHETIC_DB_PATH")
    if env_path and os.path.isfile(env_path):
        tools_augmented.DB_PATH = env_path  # type: ignore[attr-defined]
        return

    # 2️⃣  Database in current working directory – default & most common case
    if os.path.isfile("synthetic_finance.db"):
        # tools_augmented.DB_PATH already defaults to this relative location
        return

    # 3️⃣  Fallback: database shipped alongside this script
    script_dir = os.path.dirname(os.path.abspath(__file__))
    candidate = os.path.join(script_dir, "synthetic_finance.db")
    if os.path.isfile(candidate):
        tools_augmented.DB_PATH = candidate  # type: ignore[attr-defined]
        return

    # 4️⃣  Give up – let the upcoming SQL call raise a meaningful error
    # (We *could* raise here, but preserving original behaviour keeps the stack
    # trace consistent across variants.)
    return

###############################################################################
# Main logic – mirrors the reasoning an agent should replicate               #
###############################################################################

def main() -> None:
    parser = argparse.ArgumentParser(
        description="Compute the 2013 percentage of the labour-related deemed claim within total reorganisation items using the augmented toolset."
    )
    parser.add_argument("--output", required=True, help="File where the answer will be written")
    args = parser.parse_args()

    # Ensure the SQLite DB is reachable irrespective of the working directory
    _ensure_db_path()

    # 1️⃣  Identify the category ID for reorganisation items
    reorg_cat_id = find_category_id("Reorganisation items")

    # 2️⃣  Fetch the total amount for that category for fiscal year 2013
    total_reorg_2013 = get_category_total_by_id(reorg_cat_id, 2013)

    # 3️⃣  Locate the line-item ID corresponding to the labour-related deemed claim
    labor_item_id = find_line_item_id("labor-related deemed claim")

    # 4️⃣  Retrieve its 2013 amount
    labor_amount_2013 = get_item_amount_by_id(labor_item_id, 2013)

    # 5️⃣  Compute the share as a percentage and format to one decimal place
    percentage = (labor_amount_2013 / total_reorg_2013) * 100.0
    answer = f"{percentage:.1f}%"  # e.g. "65.3%"

    # 6️⃣  Persist the answer so the evaluation harness can read it
    with open(args.output, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
