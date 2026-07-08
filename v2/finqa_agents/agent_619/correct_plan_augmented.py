import argparse
from pathlib import Path

# ---------------------------------------------------------------------------
# Import tool-layer helpers.  Immediately after importing we patch the private
# _DB_PATH inside *tools_augmented* so that it points to the correct SQLite
# file created by `synthetic_db_generator_augmented.py`.
# ---------------------------------------------------------------------------
import tools_augmented as t  # noqa: E402, import placed early intentionally

# ---------------------------------------------------------------------------
# Hot-patch the internal DB path used by the helper library.
# In the previous version `tools_augmented.py` derived its DB path via
#   Path(__file__).with_suffix(".db")
# which results in something like "tools_augmented.db" – a file that does not
# exist.  That, in turn, caused the runtime failure:
#     sqlite3.OperationalError: no such table: executives
# We correct this here by pointing the module to the real DB:  *synthetic_finance.db*
# ---------------------------------------------------------------------------
EXPECTED_DB_PATH = Path(__file__).parent / "synthetic_finance.db"
if getattr(t, "_DB_PATH", None) != EXPECTED_DB_PATH:
    t._DB_PATH = EXPECTED_DB_PATH  # type: ignore[attr-defined]
    # `t._get_connection` is memoised with `lru_cache`; we must clear the cache so
    # the next call will open the right file.
    if hasattr(t, "_get_connection") and hasattr(t._get_connection, "cache_clear"):
        t._get_connection.cache_clear()  # type: ignore[attr-defined]

# Now import the public helpers that we will need for the reasoning chain.
from tools_augmented import (  # noqa: E402, module patched above is now correct
    find_executive_id_by_name,
    get_option_grant_details,
    get_exercise_price_for_year,
    compute_dollar_value,
    convert_to_millions,
)

# ---------------------------------------------------------------------------
# CONSTANTS – parameters dictated by the evaluation question
# ---------------------------------------------------------------------------
OFFICER_NAME_IN_REPORT = "j . wayne leonard"
GRANT_YEAR = 2008


def main() -> None:
    """Compute the total value (in millions of USD) of J. Wayne Leonard’s 2008
    stock-option grant via the *augmented* tool chain and write the answer to
    the file specified by `--output`.
    """
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to write the plain-text answer")
    args = parser.parse_args()

    # 1️⃣  Map the human-readable name to the internal `executive_id`.
    exec_id = find_executive_id_by_name(OFFICER_NAME_IN_REPORT)
    if exec_id is None:
        raise RuntimeError("Executive not found – name mismatch with DB records.")

    # 2️⃣  Gather the option-grant details for the specified calendar year.
    grant = get_option_grant_details(exec_id, GRANT_YEAR)
    if grant is None:
        raise RuntimeError("No option-grant data found for the executive/year pair.")

    option_count = grant["option_count"]

    # 3️⃣  Retrieve the applicable exercise price for that year.
    exercise_price = get_exercise_price_for_year(GRANT_YEAR)

    # 4️⃣  Calculate the gross dollar value and convert to millions (1-dp rounding).
    gross_dollars = compute_dollar_value(option_count, exercise_price)
    value_millions = convert_to_millions(gross_dollars, precision=1)

    # 5️⃣  Persist answer exactly – e.g. "18.9"
    Path(args.output).write_text(str(value_millions))


if __name__ == "__main__":
    main()