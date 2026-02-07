from __future__ import annotations

import sqlite3
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable

from flask import Flask, flash, redirect, render_template, request, url_for

BASE_DIR = Path(__file__).resolve().parent
DB_PATH = BASE_DIR / "inventory.db"

app = Flask(__name__)
app.config["SECRET_KEY"] = "dev-secret-key"


@dataclass
class InventoryItem:
    id: int
    name: str
    quantity: int
    location: str
    sku: str
    notes: str


def get_connection() -> sqlite3.Connection:
    connection = sqlite3.connect(DB_PATH)
    connection.row_factory = sqlite3.Row
    return connection


def init_db() -> None:
    with get_connection() as connection:
        connection.execute(
            """
            CREATE TABLE IF NOT EXISTS inventory (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                quantity INTEGER NOT NULL,
                location TEXT NOT NULL,
                sku TEXT NOT NULL,
                notes TEXT NOT NULL
            )
            """
        )


def fetch_items() -> list[InventoryItem]:
    with get_connection() as connection:
        rows = connection.execute(
            "SELECT id, name, quantity, location, sku, notes FROM inventory ORDER BY id DESC"
        ).fetchall()
    return [
        InventoryItem(
            id=row["id"],
            name=row["name"],
            quantity=row["quantity"],
            location=row["location"],
            sku=row["sku"],
            notes=row["notes"],
        )
        for row in rows
    ]


@app.before_request
def ensure_db() -> None:
    init_db()


@app.route("/")
def index() -> str:
    items = fetch_items()
    return render_template("index.html", items=items)


@app.route("/add", methods=["GET", "POST"])
def add_item() -> str:
    if request.method == "POST":
        name = request.form.get("name", "").strip()
        quantity = request.form.get("quantity", "0").strip()
        location = request.form.get("location", "").strip()
        sku = request.form.get("sku", "").strip()
        notes = request.form.get("notes", "").strip()

        if not name or not location or not sku:
            flash("Name, location, and SKU are required.")
            return render_template("item_form.html", form_title="Add Item")

        try:
            quantity_value = int(quantity)
        except ValueError:
            flash("Quantity must be a whole number.")
            return render_template("item_form.html", form_title="Add Item")

        with get_connection() as connection:
            connection.execute(
                """
                INSERT INTO inventory (name, quantity, location, sku, notes)
                VALUES (?, ?, ?, ?, ?)
                """,
                (name, quantity_value, location, sku, notes),
            )

        flash("Item added to inventory.")
        return redirect(url_for("index"))

    return render_template("item_form.html", form_title="Add Item")


@app.route("/edit/<int:item_id>", methods=["GET", "POST"])
def edit_item(item_id: int) -> str:
    with get_connection() as connection:
        row = connection.execute(
            "SELECT id, name, quantity, location, sku, notes FROM inventory WHERE id = ?",
            (item_id,),
        ).fetchone()

    if row is None:
        flash("Item not found.")
        return redirect(url_for("index"))

    if request.method == "POST":
        name = request.form.get("name", "").strip()
        quantity = request.form.get("quantity", "0").strip()
        location = request.form.get("location", "").strip()
        sku = request.form.get("sku", "").strip()
        notes = request.form.get("notes", "").strip()

        if not name or not location or not sku:
            flash("Name, location, and SKU are required.")
            return render_template(
                "item_form.html", form_title="Edit Item", item=row
            )

        try:
            quantity_value = int(quantity)
        except ValueError:
            flash("Quantity must be a whole number.")
            return render_template(
                "item_form.html", form_title="Edit Item", item=row
            )

        with get_connection() as connection:
            connection.execute(
                """
                UPDATE inventory
                SET name = ?, quantity = ?, location = ?, sku = ?, notes = ?
                WHERE id = ?
                """,
                (name, quantity_value, location, sku, notes, item_id),
            )

        flash("Item updated.")
        return redirect(url_for("index"))

    return render_template("item_form.html", form_title="Edit Item", item=row)


@app.route("/delete/<int:item_id>", methods=["POST"])
def delete_item(item_id: int) -> str:
    with get_connection() as connection:
        connection.execute("DELETE FROM inventory WHERE id = ?", (item_id,))

    flash("Item removed.")
    return redirect(url_for("index"))


if __name__ == "__main__":
    init_db()
    app.run(host="0.0.0.0", port=5000, debug=True)
