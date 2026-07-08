import json
import argparse


def main():
    parser = argparse.ArgumentParser(description="Compute percentage of leased floor space by business segment at December 31, 2010.")
    parser.add_argument("--output", required=True, help="Path to file where the answer will be written")
    args = parser.parse_args()

    # Table manually transcribed from the 10-K excerpt (values in millions of square feet)
    table = [
        {
            "segment": "aeronautics",
            "owned": 5.2,
            "leased": 3.7,
            "government_owned": 15.2,
            "total": 24.1,
        },
        {
            "segment": "electronic systems",
            "owned": 10.3,
            "leased": 11.5,
            "government_owned": 7.1,
            "total": 28.9,
        },
        {
            "segment": "information systems & global solutions",
            "owned": 2.6,
            "leased": 7.9,
            "government_owned": 0.0,  # value in the document ("2014") is clearly a typo; it is irrelevant for this calculation
            "total": 10.5,
        },
        {
            "segment": "space systems",
            "owned": 8.6,
            "leased": 1.6,
            "government_owned": 0.9,
            "total": 11.1,
        },
        {
            "segment": "corporate activities",
            "owned": 2.9,
            "leased": 0.8,
            "government_owned": 0.0,  # same typo issue as above; not used
            "total": 3.7,
        },
    ]

    # Compute totals by summing individual rows instead of relying on the pre-computed "total" row.
    leased_total = sum(row["leased"] for row in table)
    overall_total = sum(row["total"] for row in table)

    # Percentage of leased floor space (rounded to the nearest integer percent)
    leased_percentage = round((leased_total / overall_total) * 100)

    answer = f"{leased_percentage}%"

    # Write answer to output path
    with open(args.output, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    main()