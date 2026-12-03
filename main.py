from datetime import date
import os
from pathlib import Path
from typing import Literal

import psycopg2
from psycopg2.extras import RealDictCursor
from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, ConfigDict, Field

from ai_service import triage_ticket
from pii_masker import mask_ticket
from policy_retriever import retrieve_policies


PROJECT_DIR = Path(__file__).resolve().parent
load_dotenv(PROJECT_DIR / ".env")
app = FastAPI()


def get_db_connection():
    return psycopg2.connect(
        host=os.environ["DB_HOST"],
        port=int(os.environ["DB_PORT"]),
        dbname=os.environ["DB_NAME"],
        user=os.environ["DB_USER"],
        password=os.environ["DB_PASSWORD"],
    )


class TicketCreate(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    customer_name: str = Field(min_length=2)
    email: str
    category: Literal["Billing", "Login", "Refund", "Shipping", "General"]
    status: Literal["open", "pending", "closed"] = "open"
    message: str = Field(min_length=10)


@app.get("/health")
def health():
    return {"status": "ok"}


@app.get("/tickets")
def get_tickets():
    connection = get_db_connection()
    try:
        with connection.cursor(cursor_factory=RealDictCursor) as cursor:
            cursor.execute("SELECT * FROM tickets ORDER BY ticket_id")
            return cursor.fetchall()
    finally:
        connection.close()


@app.post("/tickets/{ticket_id}/triage")
def triage_ticket_endpoint(ticket_id: int):
    connection = get_db_connection()
    try:
        with connection.cursor(cursor_factory=RealDictCursor) as cursor:
            cursor.execute(
                """
                ALTER TABLE tickets
                ADD COLUMN IF NOT EXISTS ai_category TEXT,
                ADD COLUMN IF NOT EXISTS priority TEXT,
                ADD COLUMN IF NOT EXISTS draft_reply TEXT,
                ADD COLUMN IF NOT EXISTS policy_used TEXT
                """
            )
            cursor.execute(
                "SELECT * FROM tickets WHERE ticket_id = %s",
                (ticket_id,),
            )
            ticket = cursor.fetchone()
            if ticket is None:
                raise HTTPException(404, "Ticket not found")

            masked_ticket = mask_ticket(dict(ticket))
            retrieved_policies = retrieve_policies(masked_ticket["message"])
            triage_result = triage_ticket(masked_ticket, retrieved_policies)
            cursor.execute(
                """
                UPDATE tickets
                SET ai_category = %s, priority = %s, draft_reply = %s,
                    policy_used = %s
                WHERE ticket_id = %s
                RETURNING *
                """,
                (
                    triage_result["ai_category"],
                    triage_result["priority"],
                    triage_result["draft_reply"],
                    triage_result["policy_used"],
                    ticket_id,
                ),
            )
            updated_ticket = cursor.fetchone()
            if updated_ticket is None:
                raise HTTPException(404, "Ticket not found")
        connection.commit()
        return updated_ticket
    finally:
        connection.close()


@app.post("/tickets", status_code=201)
def create_ticket(ticket: TicketCreate):
    connection = get_db_connection()
    try:
        with connection.cursor(cursor_factory=RealDictCursor) as cursor:
            cursor.execute(
                "SELECT COALESCE(MAX(ticket_id), 100) + 1 AS ticket_id FROM tickets"
            )
            ticket_id = cursor.fetchone()["ticket_id"]
            ticket_data = ticket.model_dump()
            cursor.execute(
                """
                INSERT INTO tickets (
                    ticket_id,
                    customer_name,
                    email,
                    category,
                    status,
                    created_date,
                    message
                )
                VALUES (%s, %s, %s, %s, %s, %s, %s)
                RETURNING *
                """,
                (
                    ticket_id,
                    ticket_data["customer_name"],
                    ticket_data["email"],
                    ticket_data["category"],
                    ticket_data["status"],
                    date.today(),
                    ticket_data["message"],
                ),
            )
            created_ticket = cursor.fetchone()
        connection.commit()
        return created_ticket
    finally:
        connection.close()
