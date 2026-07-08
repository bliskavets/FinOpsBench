import argparse

# Step 1: Build an in-memory representation of the relevant part of the table
TABLE = {
    "2010 net revenue": 555.3,
    "volume/weather": -4.5,   # “-4.5 ( 4.5 )”  → numeric value –4.5
    "transmission equalization": 4.5,
    "other": -0.4,
    "2011 net revenue": 554.9
}


def compute_ratio():
    """Return the ratio of the volume/weather change to the transmission equalization change."""
    volume_weather = TABLE["volume/weather"]
    transmission_eq = TABLE["transmission equalization"]

    # Avoid division by zero, though it is non-zero in the data provided
    if transmission_eq == 0:
        raise ZeroDivisionError("Transmission equalization value is zero; ratio undefined.")

    ratio = volume_weather / transmission_eq
    # The desired answer is expected to be an integer –1
    return int(ratio) if ratio.is_integer() else ratio


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path where the answer should be written.")
    args = parser.parse_args()

    answer = compute_ratio()

    # Write the answer as a string so that downstream code can read it easily
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(str(answer))


if __name__ == "__main__":
    main()