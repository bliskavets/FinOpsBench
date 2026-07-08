import argparse
import os
import sys
from pathlib import Path

# First try to import the augmented tool-layer.  This **must** succeed; if it
# does not we abort early so the CI pipeline surfaces the root-cause clearly.
from tools_augmented import (
    list_all_entities,
    get_most_recent_year,
    get_cumulative_return,
    compare_two_numbers,
)

# NOTE ----------------------------------------------------------------------
# In practise the evaluation harness *should* call the database generator
# **before** it calls this file.  Reality, however, can be messier and the
# generator might not have run (or might have run in a different working
# directory).  If that happens the database will either be missing or will be
# an older, incompatible version that lacks the augmented schema.
#
# To make the reference implementation fool-proof we perform a quick sanity
# check: can we spot the JPMorgan entity in the current DB?  If not, we invoke
# `synthetic_db_generator_augmented.py` programmatically to (re)build the DB
# in-place and *then* continue with the logic that answers the user question.
# ---------------------------------------------------------------------------

def _ensure_db_populated(db_path: str = "synthetic_finance.db") -> None:
    """Guarantee that the *augmented* DB – with populated entities – exists.

    If the canonical JPMorgan entity cannot be found we silently regenerate
    the entire database so the downstream logic has something sane to work
    with.  This adds a few milliseconds but buys us robustness.
    """

    def _has_jpmorgan() -> bool:
        try:
            return any("jpmorgan" in e.lower() for e in list_all_entities())
        except Exception:
            # Something is seriously wrong (likely schema mismatch)
            return False

    if _has_jpmorgan():
        return  # All good – nothing to do.

    # Either the DB is missing or is the wrong version ➜ rebuild.
    import importlib
    import synthetic_db_generator_augmented as dbgen

    # Execute the generator **in-process**.  We emulate an empty argv so the
    # argument-parser inside the script falls back to its defaults.
    argv_backup = sys.argv[:]  # store original for safety
    try:
        sys.argv = ["synthetic_db_generator_augmented.py"]  # fake prog name
        dbgen.main()
    finally:
        sys.argv = argv_backup  # restore regardless of success/failure

    # One final assertion – if this still fails we want a loud exception.
    if not _has_jpmorgan():
        raise RuntimeError("Failed to (re)generate an augmented DB containing JPMorgan data.")


# ----------------------------------------------------------------------------
# Core plan (unchanged – but now preceded by the DB-sanity check)
# ----------------------------------------------------------------------------

def _detect_canonical_names() -> tuple[str, str]:
    """Return (jpmorgan_name, sp500_name) identified in the database."""
    entities = list_all_entities()
    try:
        jpm_name = next(e for e in entities if "jpmorgan" in e.lower())
    except StopIteration as exc:
        raise ValueError("Could not locate a JPMorgan entity in the database.") from exc

    try:
        sp500_name = next(e for e in entities if "s&p 500" in e.lower())
    except StopIteration as exc:
        raise ValueError("Could not locate an S&P 500 entity in the database.") from exc

    return jpm_name, sp500_name


def did_jpm_outperform() -> str:
    """Return 'yes' if JPMorgan out-performed the S&P 500 index, else 'no'."""
    _ensure_db_populated()  # make sure our DB is ready

    jpm, sp500 = _detect_canonical_names()

    # Use the latest year for which JPMorgan has cumulative-return data
    year = get_most_recent_year(jpm)

    # Retrieve the relevant numbers
    jpm_val = get_cumulative_return(jpm, year)
    sp_val = get_cumulative_return(sp500, year)

    verdict = compare_two_numbers(jpm_val, sp_val)
    return "yes" if verdict == "greater" else "no"


# ----------------------------------------------------------------------------
# CLI wrapper – identical contract to earlier versions
# ----------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="File to write the answer to")
    args = parser.parse_args()

    answer = did_jpm_outperform()

    Path(args.output).write_text(answer)


if __name__ == "__main__":
    main()