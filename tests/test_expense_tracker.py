import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from expense_tracker import Store, main  # noqa: E402


class StoreTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.db = Path(self.tmp.name) / "data.json"
        self.store = Store(self.db)

    def tearDown(self):
        self.tmp.cleanup()

    def test_add_and_persist(self):
        e = self.store.add(250, "Food", "lunch", "2026-12-01")
        self.assertEqual(e.id, 1)
        self.assertEqual(e.category, "food")
        again = Store(self.db)
        self.assertEqual(len(again.expenses), 1)
        self.assertEqual(again.expenses[0].note, "lunch")

    def test_ids_keep_increasing(self):
        self.store.add(10, "food", "", "2026-12-01")
        self.store.add(20, "food", "", "2026-12-02")
        self.store.delete(2)
        self.assertEqual(self.store.add(30, "food", "", "2026-12-03").id, 2)

    def test_rejects_bad_amount_and_date(self):
        with self.assertRaises(ValueError):
            self.store.add(0, "food")
        with self.assertRaises(ValueError):
            self.store.add(-5, "food")
        with self.assertRaises(ValueError):
            self.store.add(5, "food", "", "01-12-2026")
        with self.assertRaises(ValueError):
            self.store.add(5, "  ")

    def test_filter_by_month_category_search(self):
        self.store.add(100, "food", "rice and fish", "2026-12-01")
        self.store.add(50, "transport", "bus fare", "2026-12-02")
        self.store.add(70, "food", "snacks", "2026-11-20")
        self.assertEqual(len(self.store.filter(month="2026-12")), 2)
        self.assertEqual(len(self.store.filter(category="FOOD")), 2)
        self.assertEqual(len(self.store.filter(search="bus")), 1)
        self.assertEqual(len(self.store.filter(month="2026-12",
                                               category="food")), 1)

    def test_summary_and_budget(self):
        self.store.add(300, "food", "", "2026-12-01")
        self.store.add(100, "food", "", "2026-12-02")
        self.store.add(200, "rent", "", "2026-12-01")
        self.store.set_budget("2026-12", 1000)
        s = self.store.summary("2026-12")
        self.assertEqual(s["total"], 600)
        self.assertEqual(s["by_category"]["food"], 400)
        self.assertEqual(s["remaining"], 400)
        self.assertEqual(s["daily_average"], 300)

    def test_delete_missing_returns_false(self):
        self.assertFalse(self.store.delete(99))

    def test_export_csv(self):
        self.store.add(12.5, "food", "tea, biscuits", "2026-12-01")
        text = self.store.export_csv(self.store.expenses)
        lines = text.strip().splitlines()
        self.assertEqual(lines[0], "id,date,category,amount,note")
        self.assertIn('"tea, biscuits"', lines[1])
        self.assertIn("12.50", lines[1])

    def test_cli_round_trip(self):
        db = str(self.db)
        self.assertEqual(main(["--db", db, "add", "80", "transport",
                               "rickshaw", "--date", "2026-12-05"]), 0)
        self.assertEqual(main(["--db", db, "budget", "5000",
                               "--month", "2026-12"]), 0)
        self.assertEqual(main(["--db", db, "list", "--month", "2026-12"]), 0)
        self.assertEqual(main(["--db", db, "summary", "--month", "2026-12"]), 0)
        self.assertEqual(main(["--db", db, "delete", "1"]), 0)
        self.assertEqual(main(["--db", db, "delete", "1"]), 1)


if __name__ == "__main__":
    unittest.main()
