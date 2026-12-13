#!/usr/bin/env python3
"""Expense Tracker - track daily spending from the command line.

Store expenses in a local JSON file, then list, search, summarize by
month/category, set a monthly budget, and export to CSV. No account,
no internet, no dependencies - your data stays on your own computer.
"""
from __future__ import annotations

import argparse
import csv
import io
import json
import os
import sys
from collections import defaultdict
from dataclasses import asdict, dataclass, field
from datetime import date, datetime
from pathlib import Path

DEFAULT_DB = Path.home() / ".expense-tracker.json"


@dataclass
class Expense:
    id: int
    amount: float
    category: str
    note: str = ""
    date: str = field(default_factory=lambda: date.today().isoformat())

    def validate(self) -> None:
        if self.amount <= 0:
            raise ValueError("amount must be greater than 0")
        if not self.category.strip():
            raise ValueError("category must not be empty")
        # raises ValueError on a bad date
        datetime.strptime(self.date, "%Y-%m-%d")


class Store:
    """JSON-file backed expense store."""

    def __init__(self, path: Path):
        self.path = Path(path)
        self.expenses: list[Expense] = []
        self.budgets: dict[str, float] = {}  # "YYYY-MM" -> limit
        if self.path.exists():
            data = json.loads(self.path.read_text(encoding="utf-8"))
            self.expenses = [Expense(**e) for e in data.get("expenses", [])]
            self.budgets = {k: float(v) for k, v in data.get("budgets", {}).items()}

    def save(self) -> None:
        payload = {
            "expenses": [asdict(e) for e in self.expenses],
            "budgets": self.budgets,
        }
        tmp = self.path.with_suffix(self.path.suffix + ".tmp")
        tmp.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")
        os.replace(tmp, self.path)

    def add(self, amount: float, category: str, note: str = "",
            when: str | None = None) -> Expense:
        expense = Expense(
            id=max((e.id for e in self.expenses), default=0) + 1,
            amount=round(float(amount), 2),
            category=category.strip().lower(),
            note=note.strip(),
            date=when or date.today().isoformat(),
        )
        expense.validate()
        self.expenses.append(expense)
        self.save()
        return expense

    def delete(self, expense_id: int) -> bool:
        before = len(self.expenses)
        self.expenses = [e for e in self.expenses if e.id != expense_id]
        if len(self.expenses) == before:
            return False
        self.save()
        return True

    def filter(self, month: str | None = None, category: str | None = None,
               search: str | None = None) -> list[Expense]:
        rows = self.expenses
        if month:
            rows = [e for e in rows if e.date.startswith(month)]
        if category:
            rows = [e for e in rows if e.category == category.strip().lower()]
        if search:
            needle = search.lower()
            rows = [e for e in rows if needle in e.note.lower()
                    or needle in e.category]
        return sorted(rows, key=lambda e: (e.date, e.id))

    def summary(self, month: str) -> dict:
        rows = self.filter(month=month)
        by_category: dict[str, float] = defaultdict(float)
        for e in rows:
            by_category[e.category] += e.amount
        total = round(sum(e.amount for e in rows), 2)
        budget = self.budgets.get(month)
        return {
            "month": month,
            "count": len(rows),
            "total": total,
            "by_category": dict(sorted(by_category.items(),
                                       key=lambda kv: -kv[1])),
            "budget": budget,
            "remaining": round(budget - total, 2) if budget is not None else None,
            "daily_average": round(total / max(len({e.date for e in rows}), 1), 2)
            if rows else 0.0,
        }

    def set_budget(self, month: str, limit: float) -> None:
        datetime.strptime(month, "%Y-%m")
        if limit <= 0:
            raise ValueError("budget must be greater than 0")
        self.budgets[month] = round(float(limit), 2)
        self.save()

    def export_csv(self, rows: list[Expense]) -> str:
        buf = io.StringIO()
        writer = csv.writer(buf)
        writer.writerow(["id", "date", "category", "amount", "note"])
        for e in rows:
            writer.writerow([e.id, e.date, e.category, f"{e.amount:.2f}", e.note])
        return buf.getvalue()


def _fmt(amount: float) -> str:
    return f"{amount:,.2f}"


def cmd_add(store: Store, args) -> int:
    e = store.add(args.amount, args.category, args.note or "", args.date)
    print(f"Added #{e.id}: {_fmt(e.amount)}  {e.category}  {e.date}"
          + (f"  {e.note}" if e.note else ""))
    month = e.date[:7]
    s = store.summary(month)
    if s["budget"] is not None:
        print(f"{month} budget: {_fmt(s['total'])} of {_fmt(s['budget'])} "
              f"spent, {_fmt(s['remaining'])} remaining")
        if s["remaining"] < 0:
            print("Warning: you are over budget this month.")
    return 0


def cmd_list(store: Store, args) -> int:
    rows = store.filter(month=args.month, category=args.category,
                        search=args.search)
    if not rows:
        print("No expenses found.")
        return 0
    for e in rows:
        print(f"#{e.id:<4} {e.date}  {e.category:<14} {_fmt(e.amount):>10}"
              + (f"  {e.note}" if e.note else ""))
    print(f"Total: {_fmt(sum(e.amount for e in rows))} "
          f"({len(rows)} expense{'s' if len(rows) != 1 else ''})")
    return 0


def cmd_summary(store: Store, args) -> int:
    month = args.month or date.today().strftime("%Y-%m")
    s = store.summary(month)
    print(f"Summary for {month}: {s['count']} expenses, "
          f"total {_fmt(s['total'])}, daily average {_fmt(s['daily_average'])}")
    if s["by_category"]:
        widest = max(s["by_category"].values())
        for category, amount in s["by_category"].items():
            bar = "#" * max(1, round(30 * amount / widest))
            print(f"  {category:<14} {_fmt(amount):>10}  {bar}")
    if s["budget"] is not None:
        print(f"Budget: {_fmt(s['budget'])}  Remaining: {_fmt(s['remaining'])}")
    return 0


def cmd_budget(store: Store, args) -> int:
    month = args.month or date.today().strftime("%Y-%m")
    store.set_budget(month, args.limit)
    print(f"Budget for {month} set to {_fmt(args.limit)}")
    return 0


def cmd_delete(store: Store, args) -> int:
    if store.delete(args.id):
        print(f"Deleted expense #{args.id}")
        return 0
    print(f"No expense with id #{args.id}", file=sys.stderr)
    return 1


def cmd_export(store: Store, args) -> int:
    rows = store.filter(month=args.month, category=args.category)
    text = store.export_csv(rows)
    if args.output:
        Path(args.output).write_text(text, encoding="utf-8")
        print(f"Wrote {len(rows)} expenses to {args.output}")
    else:
        sys.stdout.write(text)
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="expense-tracker",
        description="Track daily spending locally: add, list, summarize, "
                    "budget and export expenses. No account needed.")
    parser.add_argument("--db", default=str(DEFAULT_DB),
                        help="data file (default: ~/.expense-tracker.json)")
    sub = parser.add_subparsers(dest="command", required=True)

    p = sub.add_parser("add", help="add an expense")
    p.add_argument("amount", type=float)
    p.add_argument("category")
    p.add_argument("note", nargs="?", default="")
    p.add_argument("--date", help="YYYY-MM-DD (default: today)")
    p.set_defaults(func=cmd_add)

    p = sub.add_parser("list", help="list expenses")
    p.add_argument("--month", help="YYYY-MM")
    p.add_argument("--category")
    p.add_argument("--search", help="search notes and categories")
    p.set_defaults(func=cmd_list)

    p = sub.add_parser("summary", help="monthly summary by category")
    p.add_argument("--month", help="YYYY-MM (default: this month)")
    p.set_defaults(func=cmd_summary)

    p = sub.add_parser("budget", help="set a monthly budget")
    p.add_argument("limit", type=float)
    p.add_argument("--month", help="YYYY-MM (default: this month)")
    p.set_defaults(func=cmd_budget)

    p = sub.add_parser("delete", help="delete an expense by id")
    p.add_argument("id", type=int)
    p.set_defaults(func=cmd_delete)

    p = sub.add_parser("export", help="export expenses as CSV")
    p.add_argument("--month", help="YYYY-MM")
    p.add_argument("--category")
    p.add_argument("-o", "--output", help="write to this file instead of stdout")
    p.set_defaults(func=cmd_export)
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        return args.func(Store(Path(args.db)), args)
    except (ValueError, json.JSONDecodeError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
