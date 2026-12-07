import unittest
import tempfile
from pathlib import Path

from fee_agent import (
    initialize,
    connect,
    ReconciliationAgent,
    LedgerWriteTool
)


class FeeAgentTests(unittest.TestCase):

    def setUp(self):

        # Each test gets its own temporary database.
        self.temp_directory = tempfile.TemporaryDirectory()

        self.db_path = Path(
            self.temp_directory.name
        ) / "test_database.db"

        initialize(self.db_path)

        self.agent = ReconciliationAgent(self.db_path)

    def tearDown(self):

        self.temp_directory.cleanup()

    # TEST 1: SUCCESSFUL PAYMENT
    def test_successful_payment(self):

        result = self.agent.run_case("CASE-01")

        self.assertEqual(
            result["state"],
            "REGISTRATION_READY"
        )

        with connect(self.db_path) as db:

            payment = db.execute("""
                SELECT *
                FROM posted_payments
                WHERE ref = 'TX-101'
            """).fetchone()

            self.assertIsNotNone(payment)

    # TEST 2: PAYMENT BELOW THRESHOLD
    def test_payment_below_threshold(self):

        result = self.agent.run_case("CASE-02")

        self.assertEqual(
            result["state"],
            "AWAITING_THRESHOLD"
        )

        with connect(self.db_path) as db:

            student = db.execute("""
                SELECT registration_enabled
                FROM students
                WHERE sid = 'SYN-002'
            """).fetchone()

            self.assertEqual(
                student["registration_enabled"],
                0
            )

    # TEST 3: WRONG STUDENT ID
    def test_student_mismatch(self):

        result = self.agent.run_case("CASE-03")

        self.assertEqual(
            result["state"],
            "MANUAL_REVIEW"
        )

        with connect(self.db_path) as db:

            count = db.execute("""
                SELECT COUNT(*)
                FROM posted_payments
                WHERE ref = 'TX-103'
            """).fetchone()[0]

            self.assertEqual(count, 0)

    # TEST 4: PENDING PAYMENT
    def test_pending_payment(self):

        result = self.agent.run_case("CASE-04")

        self.assertEqual(
            result["state"],
            "AWAITING_BANK"
        )

    # TEST 5: MISSING BANK RECORD
    def test_missing_bank_record(self):

        result = self.agent.run_case("CASE-05")

        self.assertEqual(
            result["state"],
            "AWAITING_EVIDENCE"
        )

    # TEST 6: DUPLICATE REFERENCE
    def test_duplicate_reference_posts_once(self):

        self.agent.run_case("CASE-06")
        self.agent.run_case("CASE-07")

        with connect(self.db_path) as db:

            count = db.execute("""
                SELECT COUNT(*)
                FROM posted_payments
                WHERE ref = 'TX-106'
            """).fetchone()[0]

            self.assertEqual(count, 1)

    # TEST 7: INVALID CURRENCY
    def test_invalid_currency(self):

        with connect(self.db_path) as db:

            db.execute("""
                UPDATE bank_transactions
                SET currency = 'USD'
                WHERE ref = 'TX-101'
            """)

        result = self.agent.run_case("CASE-01")

        self.assertEqual(
            result["state"],
            "MANUAL_REVIEW"
        )

    # TEST 8: CONFLICTING DUPLICATE DETAILS
    def test_conflicting_duplicate_payment(self):

        # First, post the genuine synthetic payment.
        self.agent.run_case("CASE-01")

        with connect(self.db_path) as db:

            # Simulate conflicting details in the ledger.
            db.execute("""
                UPDATE posted_payments
                SET amount_pesewas = 110000
                WHERE ref = 'TX-101'
            """)

            # The bank record still says 120000 pesewas.
            ledger = LedgerWriteTool()

            with self.assertRaises(ValueError):

                ledger.post_if_verified(
                    db,
                    "TX-101",
                    "SYN-001",
                    120000
                )


if __name__ == "__main__":
    unittest.main()