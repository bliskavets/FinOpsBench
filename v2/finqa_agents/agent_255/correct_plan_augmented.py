import argparse
from tools_augmented import (
    get_company_id,
    get_report_id,
    get_segment_revenue,
)


def compute_percentage(part: float, whole: float) -> str:
    """Return `part` as a percentage of `whole`, rounded to one decimal place."""
    pct = round((part / whole) * 100, 1)
    return f"{pct}%"


def main(output_path: str):
    # 1) Identify the company mentioned in the narrative.  We only know a
    #    substring ("ABC"), not the numeric primary key, so we discover it.
    company_id = get_company_id("ABC")

    # 2) Obtain the report identifier for fiscal year 2012.
    report_id_2012 = get_report_id(company_id, 2012)

    # 3) Pull the revenue numbers for (i) the E&P segment and (ii) the company-wide total.
    ep_revenue = get_segment_revenue(report_id_2012, "e&p")
    total_revenue = get_segment_revenue(report_id_2012, "total")

    # 4) Derive the requested percentage.
    answer = compute_percentage(ep_revenue, total_revenue)

    # 5) Persist so the evaluation harness can read it.
    with open(output_path, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="File to write the final answer")
    args = parser.parse_args()

    main(args.output)