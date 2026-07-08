import argparse
import sqlite3

# Synthetic database generator for the financial scenario.
# -------------------------------------------------------
# The DB models a very small slice of a company’s income-statement metrics
# across several years.  The only information strictly necessary for answering
# the target question ("what is the net income in 2016?") is the 2016
# Operating Income and the 2016 Income Tax Expense.  Nevertheless, extra rows
# for other metrics / years are inserted so that an agent must pick the
# relevant figures rather than assuming every entry is useful.

FINANCIAL_ROWS = [
    # year,                      metric,                          value(millions)
    (2016, "operating_income",                4570.0),
    (2016, "income_before_income_taxes",      4462.0),
    (2016, "total_nonoperating_income",       -108.0),
    (2016, "income_tax_expense",              1290.0),
    (2016, "effective_tax_rate",                28.9),

    (2015, "operating_income",                4664.0),
    (2015, "income_before_income_taxes",      4595.0),
    (2015, "total_nonoperating_income",        -69.0),
    (2015, "income_tax_expense",              1250.0),
    (2015, "effective_tax_rate",                27.2),

    (2014, "operating_income",                4474.0),
    (2014, "income_before_income_taxes",      4425.0),
    (2014, "total_nonoperating_income",        -49.0),
    (2014, "income_tax_expense",              1131.0),
    (2014, "effective_tax_rate",                25.6),

    # A handful of distracting rows for different hypothetical subsidiaries / segments.
    (2016, "operating_income_segment_A",        730.0),
    (2016, "operating_income_segment_B",       1050.0),
]


def build_db(path: str):
    conn = sqlite3.connect(path)
    cur = conn.cursor()

    # Drop table if it exists so that running the generator twice gives a clean DB.
    cur.execute("DROP TABLE IF EXISTS financial_metrics")

    cur.execute(
        """
        CREATE TABLE financial_metrics (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            year INTEGER NOT NULL,
            metric TEXT NOT NULL,
            value REAL NOT NULL
        )
        """
    )

    cur.executemany(
        "INSERT INTO financial_metrics (year, metric, value) VALUES (?, ?, ?)",
        FINANCIAL_ROWS,
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the generated sqlite database should be saved.",
    )
    args = parser.parse_args()

    build_db(args.output)


if __name__ == "__main__":
    main()