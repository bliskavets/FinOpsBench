import argparse
from pathlib import Path

from tools_augmented import (
    list_available_companies,
    get_company_id,
    list_metric_codes,
    get_metric_id,
    get_financial_value,
    compute_absolute_percent_change,
    DEFAULT_DB_PATH,
)

# We lazily import the generator so we can create the DB on-the-fly if the
# evaluation harness has not executed it yet.
try:
    from synthetic_db_generator_augmented import create_augmented_financial_db  # type: ignore
except ImportError:
    raise  # The environment is corrupted if the generator is missing.


# ---------------------------------------------------------------------------
# Helper: make sure the augmented DB exists so "tools" can open it read-only.
# ---------------------------------------------------------------------------

def _ensure_db_exists() -> None:
    if not DEFAULT_DB_PATH.exists():
        DEFAULT_DB_PATH.parent.mkdir(parents=True, exist_ok=True)
        create_augmented_financial_db(str(DEFAULT_DB_PATH))


# ---------------------------------------------------------------------------
# Core logic that follows a *multi-hop* path through the available tools.
# ---------------------------------------------------------------------------

def derive_percent_change() -> str:
    """Return the absolute % change in net revenue (2007 → 2008) for Entergy Texas."""

    # 1️⃣  Discover the exact company name present in the DB (defensive step)
    companies = list_available_companies()
    target_name = next(name for name in companies if "Entergy Texas".lower() in name.lower())

    # 2️⃣  Resolve dimension keys (company_id, metric_id)
    cid = get_company_id(target_name)

    # We purposefully *search* for the metric code to demonstrate a hop even
    # though we already know the literal string.
    metric_codes = list_metric_codes()
    net_rev_code = next(code for code in metric_codes if code == "net_revenue")
    mid = get_metric_id(net_rev_code)

    # 3️⃣  Fetch the numeric facts for the two fiscal years
    rev_2007 = get_financial_value(cid, mid, 2007)
    rev_2008 = get_financial_value(cid, mid, 2008)

    # 4️⃣  Compute the absolute percent change (rounded to 1 decimal place)
    pct = compute_absolute_percent_change(rev_2007, rev_2008)
    return f"{pct}%"


# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------

def main(output_path: str) -> None:
    _ensure_db_exists()
    answer = derive_percent_change()

    out_path = Path(output_path)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(answer, encoding="utf-8")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Compute 2007-2008 net-revenue % change for Entergy Texas.")
    parser.add_argument("--output", required=True, help="File where the answer should be written.")
    args = parser.parse_args()

    main(args.output)