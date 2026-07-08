import argparse

from tools import get_segment_revenue, calculate_percentage


def main(output_path: str):
    # Step 1 – fetch the individual revenue numbers from the database via tools
    gfs_2016_revenue = get_segment_revenue("gfs", 2016)
    total_2016_revenue = get_segment_revenue("total consolidated revenues", 2016)

    # Step 2 – compute the percentage the GFS revenue represents of total revenue
    answer = calculate_percentage(gfs_2016_revenue, total_2016_revenue)

    # Step 3 – persist the answer so the evaluation script can read it
    with open(output_path, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Compute the answer for the finance scenario question")
    parser.add_argument("--output", required=True, help="Path to the file where the answer string will be written")
    args = parser.parse_args()

    main(args.output)