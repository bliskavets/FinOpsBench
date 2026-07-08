import argparse
import json

def compute_percentage_change(old_value: float, new_value: float) -> str:
    """Compute percentage change from old_value to new_value and return as formatted string."""
    if old_value == 0:
        raise ValueError("Old value cannot be zero for percentage change calculation.")
    change = ((new_value - old_value) / old_value) * 100
    return f"{change:.2f}%"


def main():
    parser = argparse.ArgumentParser(description="Compute percentage change in DVA sensitivity between two years.")
    parser.add_argument("--output", required=True, help="Path to output file where the answer will be written.")
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # Data manually transcribed from the scenario table (in millions)
    # ------------------------------------------------------------------
    # The table states:
    # | (in millions)      | one basis-point increase in JPMorgan Chase's credit spread |
    # |--------------------|------------------------------------------------------------|
    # | December 31 2012   | $34                                                       |
    # | December 31 2011   | 35                                                        |

    data = {
        2011: 35.0,
        2012: 34.0,
    }

    old_year, new_year = 2011, 2012
    old_value = data[old_year]
    new_value = data[new_year]

    answer = compute_percentage_change(old_value, new_value)

    # Write the answer to the specified output file
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()