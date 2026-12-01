import csv
import os
from pathlib import Path

import psycopg2
from dotenv import load_dotenv


PROJECT_DIR = Path(__file__).resolve().parent
CSV_PATH = PROJECT_DIR / "data" / "clean_tickets.csv"
TICKET_COLUMNS = (
    "ticket_id",
    "customer_name",
    "email",
    "category",
    "status",
    "created_date",
    "message",
)


def main():
    load_dotenv(PROJECT_DIR / ".env")

    connection = psycopg2.connect(
        host=os.environ["DB_HOST"],
        port=int(os.environ["DB_PORT"]),
        dbname=os.environ["DB_NAME"],
        user=os.environ["DB_USER"],
        password=os.environ["DB_PASSWORD"],
    )

    try:
        with connection.cursor() as cursor:
            cursor.execute(
                """
                CREATE TABLE IF NOT EXISTS tickets (
                    ticket_id INTEGER PRIMARY KEY,
                    customer_name TEXT NOT NULL,
                    email TEXT NOT NULL,
                    category TEXT NOT NULL,
                    status TEXT NOT NULL,
                    created_date DATE NOT NULL,
                    message TEXT NOT NULL
                )
                """
            )

            processed = 0
            with CSV_PATH.open("r", newline="", encoding="utf-8") as csv_file:
                reader = csv.DictReader(csv_file)
                for row in reader:
                    cursor.execute(
                        """
                        INSERT INTO tickets VALUES (%s, %s, %s, %s, %s, %s, %s)
                        ON CONFLICT (ticket_id) DO NOTHING
                        """,
                        tuple(row[column] for column in TICKET_COLUMNS),
                    )
                    processed += 1

        connection.commit()
        print(f"Rows processed: {processed}")
    finally:
        connection.close()


if __name__ == "__main__":
    main()
