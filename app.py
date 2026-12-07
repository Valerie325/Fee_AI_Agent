from http.server import BaseHTTPRequestHandler, HTTPServer
from urllib.parse import parse_qs, urlparse, urlencode
from html import escape

from fee_agent import (
    initialize,
    connect,
    ReconciliationAgent
)


HOST = "127.0.0.1"
PORT = 8000


def money(pesewas):
    """Convert pesewas into Ghana cedis for display."""
    return f"GHS {pesewas / 100:,.2f}"


def get_dashboard_html(message="", message_type="", selected_case_id=""):

    with connect() as db:

        cases = db.execute("""
            SELECT
                cases.case_id,
                cases.sid,
                cases.ref,
                cases.state,
                cases.reason,
                students.assessed_fee_pesewas,
                students.registration_enabled
            FROM cases
            JOIN students ON cases.sid = students.sid
            ORDER BY cases.case_id
        """).fetchall()

        payments = db.execute("""
            SELECT *
            FROM posted_payments
            ORDER BY posted_at DESC
        """).fetchall()
        if selected_case_id:
            audit = db.execute("""
                SELECT *
                FROM audit
                WHERE case_id = ?
                ORDER BY audit_id DESC
            """, (selected_case_id,)).fetchall()
        else:
            audit = []

        review_count = db.execute("""
            SELECT COUNT(*)
            FROM cases
            WHERE state = 'MANUAL_REVIEW'
        """).fetchone()[0]

        payment_count = db.execute("""
            SELECT COUNT(*)
            FROM posted_payments
        """).fetchone()[0]

        enabled_count = db.execute("""
            SELECT COUNT(*)
            FROM students
            WHERE registration_enabled = 1
        """).fetchone()[0]

    case_rows = ""

    for case in cases:

        state = escape(case["state"])
        reason = escape(case["reason"] or "")
        case_id = escape(case["case_id"])

        case_rows += f"""
        <tr>
            <td>{case_id}</td>
            <td>{escape(case["sid"])}</td>
            <td>{escape(case["ref"])}</td>
            <td>
                <span class="status">{state}</span>
            </td>
            <td>{reason}</td>
            <td>
                <form method="POST" action="/reconcile">
                    <input
                        type="hidden"
                        name="case_id"
                        value="{case_id}"
                    >
                    <button type="submit">Reconcile</button>
                </form>
            </td>
        </tr>
        """

    payment_rows = ""

    for payment in payments:

        payment_rows += f"""
        <tr>
            <td>{escape(payment["ref"])}</td>
            <td>{escape(payment["sid"])}</td>
            <td>{money(payment["amount_pesewas"])}</td>
            <td>{escape(payment["posted_at"])}</td>
        </tr>
        """

    if not payment_rows:
        payment_rows = """
        <tr>
            <td colspan="4">No payments have been posted yet.</td>
        </tr>
        """

    audit_rows = ""

    for record in audit:

        audit_rows += f"""
        <tr>
            <td>{record["audit_id"]}</td>
            <td>{escape(record["case_id"])}</td>
            <td>{escape(record["step"])}</td>
            <td>{escape(record["status"])}</td>
            <td>{escape(record["reason"] or "")}</td>
        </tr>
        """

    if not audit_rows:
     audit_rows = """
    <tr>
        <td colspan="5">
            Reconcile a case to view its audit activity here.
        </td>
    </tr>
    """

    safe_message = escape(message)

    return f"""
    <!DOCTYPE html>
    <html lang="en">
    <head>
        <meta charset="UTF-8">
        <meta name="viewport" content="width=device-width, initial-scale=1.0">

        <title>Fee Reconciliation Agent</title>

        <style>
            * {{
                box-sizing: border-box;
            }}

            body {{
                margin: 0;
                font-family: Arial, sans-serif;
                background: #f4f6fb;
                color: #202638;
            }}

            header {{
                background: #172554;
                color: white;
                padding: 28px 5%;
            }}

            header h1 {{
                margin: 0 0 8px;
            }}

            header p {{
                margin: 0;
                color: #dbeafe;
            }}

            main {{
                padding: 28px 5%;
                max-width: 1500px;
                margin: auto;
            }}

            .notice {{
                background: #e0f2fe;
                padding: 14px;
                border-radius: 8px;
                margin-bottom: 20px;
            }}

            .message {{
                background: #dcfce5;
                padding: 14px;
                border-radius: 8px;
                margin-bottom: 20px;
            }}

            .cards {{
                display: grid;
                grid-template-columns: repeat(
                    auto-fit,
                    minmax(180px, 1fr)
                );
                gap: 16px;
                margin-bottom: 28px;
            }}

            .card {{
                background: white;
                padding: 22px;
                border-radius: 10px;
                box-shadow: 0 2px 8px #0000000d;
            }}

            .card h2 {{
                margin: 0;
                font-size: 30px;
                color: #1d4ed8;
            }}

            .card p {{
                margin-bottom: 0;
                color: #64748b;
            }}

            .section {{
                background: white;
                padding: 22px;
                border-radius: 10px;
                margin-bottom: 24px;
                overflow-x: auto;
            }}

            table {{
                width: 100%;
                border-collapse: collapse;
                min-width: 750px;
            }}

            th, td {{
                padding: 12px;
                border-bottom: 1px solid #e2e8f0;
                text-align: left;
                font-size: 13px;
            }}

            th {{
                background: #f8fafc;
            }}

            .status {{
                font-weight: bold;
                color: #1d4ed8;
            }}

            button {{
                background: #1d4ed8;
                color: white;
                border: none;
                padding: 9px 14px;
                border-radius: 6px;
                cursor: pointer;
            }}

            button:hover {{
                background: #1e40af;
            }}

            footer {{
                color: #64748b;
                text-align: center;
                padding: 20px;
                font-size: 13px;
            }}
        </style>
    </head>

    <body>

        <header>
            <h1>Fee Reconciliation Agent</h1>
            <p>DCIT313 | Local synthetic demonstration system</p>
        </header>

        <main>

            <div class="notice">
                <strong>Demonstration only:</strong>
                This dashboard uses fictional students and payment
                records. It is not connected to University systems.
            </div>

            {f'<div class="message">{safe_message}</div>' if safe_message else ''}

            <div class="cards">

                <div class="card">
                    <h2>{len(cases)}</h2>
                    <p>Total reported cases</p>
                </div>

                <div class="card">
                    <h2>{payment_count}</h2>
                    <p>Payments posted</p>
                </div>

                <div class="card">
                    <h2>{review_count}</h2>
                    <p>Cases requiring manual review</p>
                </div>

                <div class="card">
                    <h2>{enabled_count}</h2>
                    <p>Students meeting demo threshold</p>
                </div>

            </div>

            <section class="section">
                <h2>Reported Payment Cases</h2>

                <p>
                    Select Reconcile to let the agent check
                    a reported transaction.
                </p>

                <table>
                    <thead>
                        <tr>
                            <th>Case</th>
                            <th>Student ID</th>
                            <th>Reference</th>
                            <th>Status</th>
                            <th>Reason</th>
                            <th>Action</th>
                        </tr>
                    </thead>

                    <tbody>
                        {case_rows}
                    </tbody>
                </table>
            </section>

            <section class="section">
                <h2>Manual Review Queue</h2>

                <p>
                    Cases with conflicting or invalid evidence
                    must be checked by an authorised person.
                </p>

                <table>
                    <thead>
                        <tr>
                            <th>Case</th>
                            <th>Student ID</th>
                            <th>Reference</th>
                            <th>Status</th>
                            <th>Reason</th>
                        </tr>
                    </thead>

                    <tbody>
                        {''.join(
                            f'''
                            <tr>
                                <td>{escape(c["case_id"])}</td>
                                <td>{escape(c["sid"])}</td>
                                <td>{escape(c["ref"])}</td>
                                <td>{escape(c["state"])}</td>
                                <td>{escape(c["reason"] or "")}</td>
                            </tr>
                            '''
                            for c in cases
                            if c["state"] == "MANUAL_REVIEW"
                        ) or '<tr><td colspan="5">No cases currently require manual review.</td></tr>'}
                    </tbody>
                </table>
            </section>

            <section class="section">
                <h2>Posted Payments</h2>

                <table>
                    <thead>
                        <tr>
                            <th>Reference</th>
                            <th>Student</th>
                            <th>Amount</th>
                            <th>Date Posted</th>
                        </tr>
                    </thead>

                    <tbody>
                        {payment_rows}
                    </tbody>
                </table>
            </section>

            <section class="section">
                <h2>Audit Log</h2>

                <p>
                    This records the actions and decisions
                    made during reconciliation.
                </p>

                <table>
                    <thead>
                        <tr>
                            <th>ID</th>
                            <th>Case</th>
                            <th>Step</th>
                            <th>Status</th>
                            <th>Reason</th>
                        </tr>
                    </thead>

                    <tbody>
                        {audit_rows}
                    </tbody>
                </table>
            </section>

        </main>

        <footer>
            DCIT313 Agent Workshop | Fictional local demonstration
        </footer>

    </body>
    </html>
    """


class DashboardHandler(BaseHTTPRequestHandler):

    def do_GET(self):
        query = parse_qs(urlparse(self.path).query)
        message = query.get("message", [""])[0]
        self.send_page(message)

    def send_page(self, message=""):
        page = get_dashboard_html(message)

        self.send_response(200)
        self.send_header(
            "Content-Type",
            "text/html; charset=utf-8"
        )
        self.end_headers()

        self.wfile.write(page.encode("utf-8"))

    def do_POST(self):

        if self.path != "/reconcile":
            self.send_error(404)
            return

        length = int(self.headers.get("Content-Length", 0))
        body = self.rfile.read(length).decode("utf-8")

        form = parse_qs(body)
        case_id = form.get("case_id", [""])[0]

        try:
            agent = ReconciliationAgent()
            result = agent.run_case(case_id)

            message = (
                f'{result["case_id"]}: '
                f'{result["state"]} — {result["reason"]}'
            )

        except Exception as error:
            message = f"An error occurred: {error}"

        self.send_response(303)
        self.send_header(
            "Location",
            "/?" + urlencode({"message": message})
        )
        self.end_headers()

    def log_message(self, format, *args):
        print(format % args)


if __name__ == "__main__":

    initialize()

    server = HTTPServer(
        (HOST, PORT),
        DashboardHandler
    )

    print(f"Dashboard running at http://{HOST}:{PORT}")
    print("Press Ctrl+C to stop the server.")

    try:
        server.serve_forever()

    except KeyboardInterrupt:
        print("\nDashboard stopped.")
        server.server_close()
