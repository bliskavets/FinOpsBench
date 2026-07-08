import argparse


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to the output file where the answer will be written")
    args = parser.parse_args()

    # Data extracted from the provided table in the scenario description
    # location -> number of doors
    doors_by_location = {
        "united states and canada": 4402,
        "europe": 4421,
        "japan": 117,
    }

    total_doors = 8940  # also given explicitly in the table

    # Compute the percentage of doors located in the United States and Canada
    us_canada_doors = doors_by_location["united states and canada"]
    percentage = round((us_canada_doors / total_doors) * 100)  # rounded to the nearest whole percent

    answer = f"{percentage}%"  # format as demanded in the correct answer

    # Write the answer to the specified output file
    with open(args.output, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    main()