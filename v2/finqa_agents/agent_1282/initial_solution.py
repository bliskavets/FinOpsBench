import argparse

TABLE = {
    "o'reilly automotive inc .": {
        "december 31 , 2010": 100,
        "december 31 , 2011": 132,
        "december 31 , 2012": 148,
        "december 31 , 2013": 213,
        "december 31 , 2014": 319,
        "december 31 , 2015": 419,
    },
    "s&p 500 retail index": {
        "december 31 , 2010": 100,
        "december 31 , 2011": 103,
        "december 31 , 2012": 128,
        "december 31 , 2013": 185,
        "december 31 , 2014": 203,
        "december 31 , 2015": 252,
    },
    "s&p 500": {
        "december 31 , 2010": 100,
        "december 31 , 2011": 100,
        "december 31 , 2012": 113,
        "december 31 , 2013": 147,
        "december 31 , 2014": 164,
        "december 31 , 2015": 163,
    },
}


def calculate_roi(start_value: float, end_value: float) -> str:
    """Calculate Return on Investment (ROI) as a percentage string rounded to the nearest whole number."""
    roi = (end_value - start_value) / start_value * 100
    # Round to nearest whole number and format with percent sign
    return f"{round(roi)}%"


def main(output_path: str):
    company = "o'reilly automotive inc ."
    start_date = "december 31 , 2010"
    end_date = "december 31 , 2011"

    start_value = TABLE[company][start_date]
    end_value = TABLE[company][end_date]

    answer = calculate_roi(start_value, end_value)

    with open(output_path, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Compute ROI for O'Reilly Automotive Inc. from 2010 to 2011.")
    parser.add_argument("--output", required=True, help="Path to the output file where the answer will be written.")
    args = parser.parse_args()

    main(args.output)
