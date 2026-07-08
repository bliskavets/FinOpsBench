import argparse
import subprocess
import sys
from pathlib import Path

from tools_augmented import (
    get_company_id_by_name,
    get_beginning_balance,
    get_ending_balance,
)

# We import the DB generator so that we can (re-)create the augmented DB on the
# fly if it has not been generated yet or if it is missing the expected data.
import synthetic_db_generator_augmented as dbgen

DB_PATH = Path(__file__).with_name("synthetic_finance.db")

DEFAULT_COMPANY_NAME = "Ecolab Inc."
DEFAULT_YEAR = 2016


def _generate_augmented_db() -> None:
    """Invoke the *augmented* DB generator so the required tables / rows exist."""
    # The generator's ``main`` uses ``argparse``; the easiest way to run it
    # programmatically is to invoke it in a subprocess so we don’t disturb the
    # current interpreter’s ``sys.argv``.
    subprocess.run(
        [sys.executable, str(Path(dbgen.__file__).resolve()), "--output", str(DB_PATH)],
        check=True,
    )


def _ensure_company_present(company_name: str) -> int:
    """Return company_id; if absent, regenerate the DB once and retry."""
    company_id = get_company_id_by_name(company_name)
    if company_id is not None:
        return company_id

    # Either the DB hasn’t been generated yet or it’s stale.  Build a fresh one
    # and try again.
    _generate_augmented_db()
    company_id = get_company_id_by_name(company_name)
    if company_id is None:
        raise ValueError(f"Company '{company_name}' still not found after DB regeneration")
    return company_id


def compute_net_change(company_name: str, year: int) -> int:
    """Compute net change (ending − beginning) in allowance for doubtful accounts."""
    company_id = _ensure_company_present(company_name)
    beginning = get_beginning_balance(company_id, year)
    ending = get_ending_balance(company_id, year)
    return ending - beginning


def main():
    parser = argparse.ArgumentParser(
        description="Compute net change for Allowance for Doubtful Accounts using augmented tools"
    )
    parser.add_argument("--company", default=DEFAULT_COMPANY_NAME, help="Company name (default: Ecolab Inc.)")
    parser.add_argument("--year", type=int, default=DEFAULT_YEAR, help="Fiscal year (default: 2016)")
    parser.add_argument("--output", required=True, help="File where the answer will be written")
    args = parser.parse_args()

    net_change = compute_net_change(args.company, args.year)

    Path(args.output).write_text(str(net_change))


if __name__ == "__main__":
    main()
