from datetime import date
from pathlib import Path
from typing import Literal

import pandas as pd
from fastapi import FastAPI
from pydantic import BaseModel, ConfigDict, Field


DATA_PATH = Path(__file__).resolve().parent / "data" / "clean_tickets.csv"
app = FastAPI()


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
    tickets = pd.read_csv(DATA_PATH)
    return tickets.to_dict(orient="records")


@app.post("/tickets", status_code=201)
def create_ticket(ticket: TicketCreate):
    tickets = pd.read_csv(DATA_PATH)
    ticket_data = ticket.model_dump()
    created_ticket = {
        "ticket_id": int(tickets["ticket_id"].max()) + 1,
        **ticket_data,
        "created_date": date.today().strftime("%Y-%m-%d"),
    }

    tickets = pd.concat([tickets, pd.DataFrame([created_ticket])], ignore_index=True)
    tickets.to_csv(DATA_PATH, index=False)
    return created_ticket
