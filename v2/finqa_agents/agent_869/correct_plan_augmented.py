import argparse
from pathlib import Path
from contextlib import contextmanager
import sqlite3

# ---------------------------------------------------------------------------
# Patch the broken context-manager in tools_augmented on-the-fly
# ---------------------------------------------------------------------------
import tools_augmented as ta

@contextmanager
def _with_conn_fixed():
    """Drop-in replacement for tools_augmented._with_conn.

    The original helper was missing the @contextmanager decorator, which made
    calls such as `with _with_conn() as cur:` fail with an AttributeError.  We
    patch the module at runtime to keep the overall package structure intact
    without editing it in-place.
    """
    conn = sqlite3.connect(ta.DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    cur = conn.cursor()
    try:
        yield cur
    finally:
        conn.commit()
        conn.close()

# Monkey-patch the faulty helper BEFORE any other tool is executed.
ta._with_conn = _with_conn_fixed  # type: ignore[attr-defined]

# ---------------------------------------------------------------------------
# Import the (now functional) public tools
# ---------------------------------------------------------------------------
from tools_augmented import (  # noqa: E402  pylint: disable=wrong-import-position
    find_category_id,
    get_annual_surplus,
    get_total_surplus_for_year,
    compute_percentage,
)


# ---------------------------------------------------------------------------
# Core deterministic logic – no LLM, no magic
# ---------------------------------------------------------------------------

def derive_answer() -> str:
    """Compute the required 2014 percentage using the patched toolset."""
    # Resolve numeric ID for the Property & Casualty bucket
    pnc_id = find_category_id("property and casualty")

    # Numerator: 2014 surplus for P&C subsidiaries
    pnc_surplus_2014 = get_annual_surplus(2014, pnc_id)

    # Denominator: consolidated total surplus for 2014
    total_surplus_2014 = get_total_surplus_for_year(2014)

    # Convert to a percentage string with one decimal place
    answer = compute_percentage(pnc_surplus_2014, total_surplus_2014, precision=1)
    return answer


# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------

def main(output_path: str):
    answer = derive_answer()
    Path(output_path).write_text(answer)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Correct plan (augmented) – computes the statutory surplus share."
    )
    parser.add_argument("--output", required=True, help="File to write the final answer")
    args = parser.parse_args()
    main(args.output)
