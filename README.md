# Expense Tracker

Track your daily spending from the command line. Add expenses in seconds,
see where the money goes each month, set a budget, and export everything
to CSV for a spreadsheet. Your data stays in one local JSON file on your
own computer - no account, no internet, no dependencies.

## Who it helps

Students, freelancers, shopkeepers and anyone who wants a simple answer to
"where did my money go this month?" without installing a heavy finance app
or handing bank details to a website.

## Features

- Add an expense with amount, category, note and optional date
- List expenses filtered by month, category or search text
- Monthly summary grouped by category, with a simple bar chart and
  daily average
- Monthly budget with remaining amount and an over-budget warning
- Delete a mistaken entry by its id
- Export to CSV (open it in Excel, LibreOffice or Google Sheets)
- Pure Python 3.10+ standard library - nothing to install

## Usage

```bash
# add expenses (today's date is used unless --date is given)
python3 expense_tracker.py add 250 food "lunch with friends"
python3 expense_tracker.py add 60 transport "bus fare" --date 2026-12-01

# set this month's budget
python3 expense_tracker.py budget 15000

# see this month, or any month / category
python3 expense_tracker.py list --month 2026-12
python3 expense_tracker.py list --category food
python3 expense_tracker.py list --search bus

# monthly summary with category bars
python3 expense_tracker.py summary --month 2026-12

# export for a spreadsheet
python3 expense_tracker.py export --month 2026-12 -o december.csv

# remove a mistake (ids are shown by `list`)
python3 expense_tracker.py delete 3
```

Example summary output:

```text
Summary for 2026-12: 3 expenses, total 600.00, daily average 300.00
  food               400.00  ##############################
  rent               200.00  ###############
Budget: 1,000.00  Remaining: 400.00
```

Data is stored in `~/.expense-tracker.json` by default. Use `--db path`
before the command to keep separate books, for example one for home and
one for a small shop:

```bash
python3 expense_tracker.py --db shop.json add 1200 stock "rice sacks"
```

## Tests

```bash
python3 -m unittest discover -s tests -v
```

## License

MIT - see [LICENSE](LICENSE).
