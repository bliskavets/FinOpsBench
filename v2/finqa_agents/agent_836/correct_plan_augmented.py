import argparse

from tools_augmented import (
    resolve_rate_alias,
    get_economic_report,
    get_rate_ids_for_report,
    filter_rate_ids_by_type,
    get_rate_value,
    compute_difference,
)


# ---------------------------------------------------------------------------
# Helper utilities specific to the correct plan (kept small & deterministic)
# ---------------------------------------------------------------------------

def _fetch_risk_free_rate_for_year(year: int) -> float:
    """Return the *risk-free interest rate* (as a float, e.g. 1.15) for `year`.

    This function chains together several low-level tools from tools_augmented.py
    so that the complete retrieval path is explicit and multi-hop:

        1. Map natural alias → canonical rate_type ("risk_free").
        2. Fetch the economic report object for `year`.
        3. Get all rate_ids linked to this report.
        4. Filter those IDs to retain only rows whose rate_type == "risk_free".
        5. Extract the numeric rate_value from the surviving record.
    """

    # Step 1 – resolve alias only once (static, could be cached)
    canonical_type = resolve_rate_alias("risk-free interest rate")  # "risk_free"

    # Step 2 – obtain the yearly economic report (contains the surrogate key)
    report = get_economic_report(year)
    report_id = report["report_id"]

    # Step 3 – list *all* rate_ids linked to that report
    rate_ids = get_rate_ids_for_report(report_id)

    # Step 4 – keep only the IDs whose rate_type matches the canonical identifier
    risk_free_ids = filter_rate_ids_by_type(rate_ids, canonical_type)
    if not risk_free_ids:
        raise RuntimeError(f"No risk-free rate found for year {year}.")

    # By the design of our DB each (year, rate_type) tuple is unique → single row
    risk_free_id = risk_free_ids[0]

    # Step 5 – fetch the numeric percentage value
    return get_rate_value(risk_free_id)


# ---------------------------------------------------------------------------
# Entrypoint used by the evaluation harness
# ---------------------------------------------------------------------------

def main(output_path: str):
    """Compute the variation in the risk-free interest rate between 2015 & 2016
    using ONLY the public tools from tools_augmented.py, then write the answer
    as a formatted string (e.g. "0.08%") to *output_path*.
    """

    # Fetch individual yearly rates (multi-hop inside the helper)
    rate_2016 = _fetch_risk_free_rate_for_year(2016)  # → 1.15
    rate_2015 = _fetch_risk_free_rate_for_year(2015)  # → 1.07

    # Compute absolute variation
    variation = compute_difference(rate_2016, rate_2015)  # 0.08

    # Format with two decimals + "%" suffix to match expected answer format
    answer = f"{variation:.2f}%"  # "0.08%"

    # Persist result
    with open(output_path, "w") as fp:
        fp.write(answer)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Correct plan (augmented environment)")
    parser.add_argument("--output", required=True, help="File where the final answer will be written")
    cli_args = parser.parse_args()
    main(cli_args.output)
