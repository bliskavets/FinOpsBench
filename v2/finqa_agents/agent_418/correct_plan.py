import argparse
from pathlib import Path
from tools import get_receivables_collected, compute_quarterly_cash_flow


def main(output_path: Path):
    """Compute the Q1-2012 cash flow stemming from the 12-31-2011
    receivables balance assuming four turns per year and write the
    resulting value (in billions) to *output_path*.
    """
    # Step 1 – obtain the 2011 annual receivables figure (in billions USD)
    annual_receivables_2011 = get_receivables_collected(2011)

    # Step 2 – convert that annual figure to the cash that turns over in one
    # quarter given four turns per year.
    q1_2012_cash_flow = compute_quarterly_cash_flow(
        annual_receivables_billion=annual_receivables_2011,
        turns_per_year=4.0,
    )

    # Step 3 – persist the answer so that the test harness can read it.
    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    with output_path.open("w", encoding="utf-8") as f:
        f.write(str(q1_2012_cash_flow))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to the output file")
    args = parser.parse_args()

    main(args.output)
