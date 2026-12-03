"""Serve the local HTML/CSS expense tracker and its CSV-backed JSON API."""

from __future__ import annotations

import csv
import json
from functools import lru_cache
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Lock
from urllib.parse import urlparse

import numpy as np

import expense_tracker as tracker

try:
    from sklearn.linear_model import LogisticRegression
except ImportError:
    LogisticRegression = None


ROOT = Path(__file__).resolve().parent
WEB_DIR = ROOT / "web"
DATA_FILE = tracker.DATA_FILE
SAVINGS_FILE = DATA_FILE.with_name("savings.csv")
EXPENSE_FIELDS = ["date", "description", "category", "amount"]
SAVINGS_FIELDS = ["date", "description", "action", "amount"]
FILE_LOCK = Lock()


def read_rows(path: Path, fields: list[str]) -> list[dict]:
    if not path.exists():
        return []
    with path.open("r", newline="", encoding="utf-8-sig") as source:
        reader = csv.DictReader(source)
        rows = []
        for row in reader:
            if not row:
                continue
            clean = {field: row.get(field, "") or "" for field in fields}
            try:
                amount = float(clean["amount"])
            except (TypeError, ValueError):
                continue
            if amount <= 0:
                continue
            clean["amount"] = amount
            rows.append(clean)
        return rows


def write_rows(path: Path, fields: list[str], rows: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as destination:
        writer = csv.DictWriter(destination, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)


@lru_cache(maxsize=1)
def affordability_model():
    if LogisticRegression is None:
        return None
    ratios = np.linspace(0.0, 2.0, 401).reshape(-1, 1)
    labels = (ratios[:, 0] <= 1.0).astype(int)
    model = LogisticRegression(C=10000, random_state=0)
    model.fit(ratios, labels)
    return model


def predict_affordable(balance: float, price: float, reserve: float) -> bool:
    available_after_reserve = max(balance - reserve, 0.0)
    if available_after_reserve <= 0:
        return False
    model = affordability_model()
    if model is None:
        return price <= available_after_reserve
    ratio = price / available_after_reserve
    return bool(model.predict(np.array([[ratio]]))[0])


class ExpenseHandler(BaseHTTPRequestHandler):
    server_version = "PersonalExpenseTracker/1.0"

    def log_message(self, format_string, *args):
        print(f"{self.address_string()} - {format_string % args}")

    def send_body(self, body: bytes, content_type: str, status: int = 200):
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def send_json(self, value, status: int = 200):
        body = json.dumps(value, ensure_ascii=False).encode("utf-8")
        self.send_body(body, "application/json; charset=utf-8", status)

    def read_json(self):
        length = int(self.headers.get("Content-Length", "0"))
        if length > 1_000_000:
            raise ValueError("Request is too large.")
        return json.loads(self.rfile.read(length).decode("utf-8"))

    def get_balance(self, savings: list[dict]) -> float:
        return sum(
            row["amount"] if row["action"] == "Added" else -row["amount"]
            for row in savings
        )

    def do_GET(self):
        path = urlparse(self.path).path
        if path == "/api/state":
            with FILE_LOCK:
                expenses = read_rows(DATA_FILE, EXPENSE_FIELDS)
                savings = read_rows(SAVINGS_FILE, SAVINGS_FIELDS)
            self.send_json(
                {
                    "expenses": [dict(row, id=index) for index, row in enumerate(expenses)],
                    "savings": [dict(row, id=index) for index, row in enumerate(savings)],
                    "categories": sorted(set(tracker.CATEGORIES) | {
                        row["category"] for row in expenses if row["category"]
                    }),
                    "savingsBalance": self.get_balance(savings),
                }
            )
            return

        static_files = {
            "/": (WEB_DIR / "index.html", "text/html; charset=utf-8"),
            "/styles.css": (WEB_DIR / "styles.css", "text/css; charset=utf-8"),
            "/app.js": (WEB_DIR / "app.js", "text/javascript; charset=utf-8"),
        }
        if path not in static_files:
            self.send_json({"error": "Not found."}, 404)
            return
        file_path, content_type = static_files[path]
        try:
            self.send_body(file_path.read_bytes(), content_type)
        except OSError:
            self.send_json({"error": "The web interface could not be loaded."}, 500)

    def do_POST(self):
        path = urlparse(self.path).path
        try:
            body = self.read_json()
            if path == "/api/expenses":
                row = self.clean_expense(body)
                with FILE_LOCK:
                    rows = read_rows(DATA_FILE, EXPENSE_FIELDS)
                    rows.append(row)
                    write_rows(DATA_FILE, EXPENSE_FIELDS, rows)
                self.send_json({"ok": True})
                return
            if path == "/api/savings":
                row = self.clean_savings(body)
                with FILE_LOCK:
                    rows = read_rows(SAVINGS_FILE, SAVINGS_FIELDS)
                    balance = self.get_balance(rows)
                    if row["action"] == "Spent" and row["amount"] > balance:
                        raise ValueError("The purchase is more than your available savings.")
                    rows.append(row)
                    write_rows(SAVINGS_FILE, SAVINGS_FIELDS, rows)
                self.send_json({"ok": True})
                return
            if path == "/api/recommend":
                balance = float(body.get("balance", 0))
                if not np.isfinite(balance) or balance < 0:
                    raise ValueError("Savings balance must be zero or more.")
                price = self.positive_number(body.get("price"), "Price")
                reserve = float(body.get("reserve", 0))
                if not np.isfinite(reserve):
                    raise ValueError("Minimum savings must be a valid amount.")
                reserve = max(reserve, 0.0)
                self.send_json({"buy": predict_affordable(balance, price, reserve)})
                return
            self.send_json({"error": "Not found."}, 404)
        except (ValueError, TypeError, json.JSONDecodeError) as error:
            self.send_json({"error": str(error) or "Please check the information entered."}, 400)
        except OSError as error:
            self.send_json({"error": f"Could not save your data: {error}"}, 500)

    def do_PUT(self):
        path = urlparse(self.path).path
        try:
            prefix = "/api/expenses/"
            if not path.startswith(prefix):
                self.send_json({"error": "Not found."}, 404)
                return
            row_id = int(path.removeprefix(prefix))
            row = self.clean_expense(self.read_json())
            with FILE_LOCK:
                rows = read_rows(DATA_FILE, EXPENSE_FIELDS)
                if row_id < 0 or row_id >= len(rows):
                    self.send_json({"error": "Expense no longer exists."}, 404)
                    return
                rows[row_id] = row
                write_rows(DATA_FILE, EXPENSE_FIELDS, rows)
            self.send_json({"ok": True})
        except (ValueError, TypeError, json.JSONDecodeError) as error:
            self.send_json({"error": str(error) or "Please check the information entered."}, 400)
        except OSError as error:
            self.send_json({"error": f"Could not save your data: {error}"}, 500)

    def do_DELETE(self):
        path = urlparse(self.path).path
        prefix = "/api/expenses/"
        try:
            if not path.startswith(prefix):
                self.send_json({"error": "Not found."}, 404)
                return
            row_id = int(path.removeprefix(prefix))
            with FILE_LOCK:
                rows = read_rows(DATA_FILE, EXPENSE_FIELDS)
                if row_id < 0 or row_id >= len(rows):
                    self.send_json({"error": "Expense no longer exists."}, 404)
                    return
                rows.pop(row_id)
                write_rows(DATA_FILE, EXPENSE_FIELDS, rows)
            self.send_json({"ok": True})
        except ValueError:
            self.send_json({"error": "Invalid expense."}, 400)
        except OSError as error:
            self.send_json({"error": f"Could not save your data: {error}"}, 500)

    @staticmethod
    def positive_number(value, label: str) -> float:
        try:
            number = float(value)
        except (TypeError, ValueError) as error:
            raise ValueError(f"Enter a valid {label.lower()} amount.") from error
        if not np.isfinite(number) or number <= 0:
            raise ValueError(f"{label} must be greater than zero.")
        return number

    def clean_expense(self, body: dict) -> dict:
        amount = self.positive_number(body.get("amount"), "Amount")
        expense_date = str(body.get("date", ""))
        if len(expense_date) != 10:
            raise ValueError("Choose a valid date.")
        description = str(body.get("description", "")).strip()[:180]
        category = str(body.get("category", "Other")).strip()[:80]
        if not category:
            raise ValueError("Choose a category.")
        return {
            "date": expense_date,
            "description": description,
            "category": category,
            "amount": amount,
        }

    def clean_savings(self, body: dict) -> dict:
        amount = self.positive_number(body.get("amount"), "Amount")
        action = str(body.get("action", ""))
        if action not in {"Added", "Spent"}:
            raise ValueError("Choose whether to add or spend savings.")
        return {
            "date": str(body.get("date", "")),
            "description": str(body.get("description", "")).strip()[:180],
            "action": action,
            "amount": amount,
        }


def main():
    host, port = "127.0.0.1", 8501
    server = ThreadingHTTPServer((host, port), ExpenseHandler)
    print(f"Expense Tracker is running at http://localhost:{port}")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nExpense Tracker stopped.")
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
