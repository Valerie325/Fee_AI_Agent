
import sqlite3
from pathlib import Path
from datetime import datetime, timezone
from contextlib import contextmanager


# ==========================================
# DATABASE CONNECTION
# ==========================================

DB_PATH = Path(__file__).with_name("sandbox.db")


@contextmanager
def connect(db_path=DB_PATH):
    db = sqlite3.connect(str(db_path))
    db.row_factory = sqlite3.Row
    db.execute("PRAGMA foreign_keys=ON")

    try:
        with db:
            yield db
    finally:
        db.close()


# ==========================================
# DATABASE INITIALIZATION
# ==========================================

def initialize(db_path=DB_PATH):

    with connect(db_path) as db:

        db.execute("""
            CREATE TABLE IF NOT EXISTS students (
                sid TEXT PRIMARY KEY,
                assessed_fee_pesewas INTEGER NOT NULL,
                registration_enabled INTEGER NOT NULL DEFAULT 0
            )
        """)

        db.execute("""
            CREATE TABLE IF NOT EXISTS bank_transactions (
                ref TEXT PRIMARY KEY,
                sid TEXT NOT NULL,
                amount_pesewas INTEGER NOT NULL,
                currency TEXT NOT NULL,
                settlement_status TEXT NOT NULL,
                FOREIGN KEY (sid) REFERENCES students(sid)
            )
        """)

        db.execute("""
            CREATE TABLE IF NOT EXISTS posted_payments (
                ref TEXT PRIMARY KEY,
                sid TEXT NOT NULL,
                amount_pesewas INTEGER NOT NULL,
                posted_at TEXT NOT NULL,
                FOREIGN KEY (sid) REFERENCES students(sid)
            )
        """)

        db.execute("""
            CREATE TABLE IF NOT EXISTS cases (
                case_id TEXT PRIMARY KEY,
                sid TEXT NOT NULL,
                ref TEXT NOT NULL,
                state TEXT NOT NULL,
                reason TEXT
            )
        """)

        db.execute("""
            CREATE TABLE IF NOT EXISTS audit (
                audit_id INTEGER PRIMARY KEY AUTOINCREMENT,
                case_id TEXT NOT NULL,
                step TEXT NOT NULL,
                status TEXT NOT NULL,
                reason TEXT,
                created_at TEXT NOT NULL
            )
        """)

        # Synthetic student records
        students = [
            ("SYN-001", 200000, 0),
            ("SYN-002", 300000, 0),
            ("SYN-003", 200000, 0),
            ("SYN-004", 200000, 0),
            ("SYN-005", 200000, 0),
            ("SYN-006", 200000, 0)
        ]

        db.executemany("""
            INSERT OR IGNORE INTO students
            (sid, assessed_fee_pesewas, registration_enabled)
            VALUES (?, ?, ?)
        """, students)

        # Synthetic bank transactions
        transactions = [
            ("TX-101", "SYN-001", 120000, "GHS", "SETTLED"),
            ("TX-102", "SYN-002", 60000, "GHS", "SETTLED"),
            ("TX-103", "SYN-004", 100000, "GHS", "SETTLED"),
            ("TX-104", "SYN-004", 50000, "GHS", "PENDING"),
            ("TX-106", "SYN-006", 120000, "GHS", "SETTLED")
        ]

        db.executemany("""
            INSERT OR IGNORE INTO bank_transactions
            (ref, sid, amount_pesewas, currency, settlement_status)
            VALUES (?, ?, ?, ?, ?)
        """, transactions)

        # Seven synthetic reconciliation cases
        cases = [
            ("CASE-01", "SYN-001", "TX-101", "REPORTED",
             "Payment not reflected"),

            ("CASE-02", "SYN-002", "TX-102", "REPORTED",
             "Payment below threshold"),

            ("CASE-03", "SYN-003", "TX-103", "REPORTED",
             "Student identity mismatch"),

            ("CASE-04", "SYN-004", "TX-104", "REPORTED",
             "Bank settlement pending"),

            ("CASE-05", "SYN-005", "TX-105", "REPORTED",
             "Transaction reference not found"),

            ("CASE-06", "SYN-006", "TX-106", "REPORTED",
             "Payment reconciliation request"),

            ("CASE-07", "SYN-006", "TX-106", "REPORTED",
             "Duplicate payment submission")
        ]

        db.executemany("""
            INSERT OR IGNORE INTO cases
            (case_id, sid, ref, state, reason)
            VALUES (?, ?, ?, ?, ?)
        """, cases)


# ==========================================
# AUDIT LOGGING
# ==========================================

def log_action(db, case_id, step, status, reason=""):

    db.execute("""
        INSERT INTO audit
        (case_id, step, status, reason, created_at)
        VALUES (?, ?, ?, ?, ?)
    """, (
        case_id,
        step,
        status,
        reason,
        datetime.now(timezone.utc).isoformat()
    ))


# ==========================================
# BANK READ TOOL
# ==========================================

class BankReadTool:

    def lookup(self, db, ref):

        return db.execute("""
            SELECT *
            FROM bank_transactions
            WHERE ref = ?
        """, (ref,)).fetchone()


# ==========================================
# LEDGER WRITE TOOL
# ==========================================

class LedgerWriteTool:

    def post_if_verified(self, db, ref, sid, amount_pesewas):

        # Independently verify bank evidence
        bank = db.execute("""
            SELECT *
            FROM bank_transactions
            WHERE ref = ?
        """, (ref,)).fetchone()

        if (
            bank is None
            or bank["settlement_status"] != "SETTLED"
            or bank["sid"] != sid
            or bank["currency"] != "GHS"
            or bank["amount_pesewas"] != amount_pesewas
            or amount_pesewas <= 0
        ):
            raise ValueError("Payment verification failed")

        # Check for an existing payment reference
        existing = db.execute("""
            SELECT *
            FROM posted_payments
            WHERE ref = ?
        """, (ref,)).fetchone()

        if existing:

            if (
                existing["sid"] == sid
                and existing["amount_pesewas"] == amount_pesewas
            ):
                return "ALREADY_POSTED"

            raise ValueError(
                "Duplicate reference has conflicting payment details"
            )

        # Post verified payment
        db.execute("""
            INSERT INTO posted_payments
            (ref, sid, amount_pesewas, posted_at)
            VALUES (?, ?, ?, ?)
        """, (
            ref,
            sid,
            amount_pesewas,
            datetime.now(timezone.utc).isoformat()
        ))

        return "POSTED"


# ==========================================
# REGISTRATION TOOL
# ==========================================

class RegistrationTool:

    def recheck(self, db, sid, min_share_percent=50):

        student = db.execute("""
            SELECT *
            FROM students
            WHERE sid = ?
        """, (sid,)).fetchone()

        if student is None:
            raise ValueError("Student not found")

        assessed_fee = student["assessed_fee_pesewas"]

        if assessed_fee <= 0:
            raise ValueError("Invalid assessed fee")

        received = db.execute("""
            SELECT COALESCE(SUM(amount_pesewas), 0)
            FROM posted_payments
            WHERE sid = ?
        """, (sid,)).fetchone()[0]

        eligible = (
            received * 100 >= assessed_fee * min_share_percent
        )

        db.execute("""
            UPDATE students
            SET registration_enabled = ?
            WHERE sid = ?
        """, (1 if eligible else 0, sid))

        return {
            "student_id": sid,
            "amount_paid_pesewas": received,
            "assessed_fee_pesewas": assessed_fee,
            "eligible": eligible
        }


# ==========================================
# RECONCILIATION AGENT
# ==========================================

class ReconciliationAgent:

    def __init__(self, db_path=DB_PATH):

        self.db_path = db_path
        self.bank_tool = BankReadTool()
        self.ledger_tool = LedgerWriteTool()
        self.registration_tool = RegistrationTool()

    def update_case(self, db, case_id, state, reason):

        db.execute("""
            UPDATE cases
            SET state = ?, reason = ?
            WHERE case_id = ?
        """, (state, reason, case_id))

        log_action(
            db,
            case_id,
            "DECISION",
            state,
            reason
        )

        # Always return a dictionary
        return {
            "case_id": case_id,
            "state": state,
            "reason": reason
        }

    def run_case(self, case_id):

        with connect(self.db_path) as db:

            # OBSERVE
            case = db.execute("""
                SELECT *
                FROM cases
                WHERE case_id = ?
            """, (case_id,)).fetchone()

            if case is None:
                raise ValueError("Case not found")

            sid = case["sid"]
            ref = case["ref"]

            log_action(
                db,
                case_id,
                "OBSERVE",
                "STARTED",
                "Checking reported payment"
            )

            # VERIFY BANK EVIDENCE
            transaction = self.bank_tool.lookup(db, ref)

            if transaction is None:
                return self.update_case(
                    db,
                    case_id,
                    "AWAITING_EVIDENCE",
                    "No matching bank transaction found"
                )

            if transaction["settlement_status"] == "PENDING":
                return self.update_case(
                    db,
                    case_id,
                    "AWAITING_BANK",
                    "Bank settlement is still pending"
                )

            if transaction["settlement_status"] != "SETTLED":
                return self.update_case(
                    db,
                    case_id,
                    "MANUAL_REVIEW",
                    "Unexpected settlement status"
                )

            if transaction["sid"] != sid:
                return self.update_case(
                    db,
                    case_id,
                    "MANUAL_REVIEW",
                    "Student ID does not match"
                )

            if transaction["currency"] != "GHS":
                return self.update_case(
                    db,
                    case_id,
                    "MANUAL_REVIEW",
                    "Incorrect currency"
                )

            if transaction["amount_pesewas"] <= 0:
                return self.update_case(
                    db,
                    case_id,
                    "MANUAL_REVIEW",
                    "Invalid payment amount"
                )

            log_action(
                db,
                case_id,
                "VERIFY",
                "PASSED",
                "Bank evidence verified"
            )

            # ACT: POST VERIFIED PAYMENT
            try:

                result = self.ledger_tool.post_if_verified(
                    db,
                    ref,
                    sid,
                    transaction["amount_pesewas"]
                )

            except ValueError as error:

                return self.update_case(
                    db,
                    case_id,
                    "MANUAL_REVIEW",
                    str(error)
                )

            log_action(
                db,
                case_id,
                "LEDGER",
                result,
                "Ledger posting check completed"
            )

            # REVIEW: CHECK REGISTRATION THRESHOLD
            registration = self.registration_tool.recheck(
                db,
                sid
            )

            if registration["eligible"]:

                return self.update_case(
                    db,
                    case_id,
                    "REGISTRATION_READY",
                    "Minimum fee threshold reached"
                )

            return self.update_case(
                db,
                case_id,
                "AWAITING_THRESHOLD",
                "Payment posted but minimum fee threshold not reached"
            )


# ==========================================
# MAIN PROGRAM
# ==========================================

if __name__ == "__main__":

    initialize()

    print("Database created successfully!")
    print(f"Database location: {DB_PATH}")
