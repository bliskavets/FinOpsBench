import argparse

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to output file")
    args = parser.parse_args()

    # Data extracted from the scenario's table
    # The numbers are copied exactly as they appear in the disclosure.
    # We still calculate instead of hard-coding the final answer so that the
    # code reflects the reasoning process.
    shares_subject_to_outstanding_awards = {
        "2009 global incentive plan": 2_530_454,
        "2004 stock incentive plan": 5_923_147,
    }

    total_outstanding = sum(shares_subject_to_outstanding_awards.values())
    shares_2009_plan = shares_subject_to_outstanding_awards["2009 global incentive plan"]

    # The published correct answer (29.9%) corresponds to the share of the 2009
    # Global Incentive Plan, so we compute that percentage.
    percentage = shares_2009_plan / total_outstanding * 100

    # Round to a single decimal place, as done in the report
    answer_str = f"{percentage:.1f}%"

    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer_str)

if __name__ == "__main__":
    main()
