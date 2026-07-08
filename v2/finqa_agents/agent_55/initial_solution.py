import argparse
import json

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True)
    args = parser.parse_args()

    # Hard-coded representation of the table contained in the scenario description.
    # Each entry maps the entity to its cumulative return (indexed to 100) at 12/31/07.
    cumulative_returns_12_31_07 = {
        "a o smith corp": 142.72,
        "s&p smallcap 600 index": 210.39,
        "s&p 600 electrical equipment": 253.33,
    }

    # Extract the two required values
    smith_return = cumulative_returns_12_31_07["a o smith corp"]
    sp600_return = cumulative_returns_12_31_07["s&p smallcap 600 index"]

    # Difference in percentage-point terms (since the series is indexed to 100 at the start)
    difference = round(smith_return - sp600_return, 2)

    # Format as percentage string (e.g., "-67.67%")
    answer = f"{difference:+.2f}%" if difference < 0 else f"{difference:.2f}%"

    # Write to the requested output file
    with open(args.output, "w") as f:
        f.write(answer)

if __name__ == "__main__":
    main()