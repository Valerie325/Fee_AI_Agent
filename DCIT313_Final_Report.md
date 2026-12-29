
# DCIT313 – AI Agent Workshop
## Fee Reconciliation and Registration Support System

### 1. Project Overview

This project demonstrates an AI-assisted fee reconciliation and
registration support system using fictional student and bank data.

The agent follows five stages:
Observe, Verify, Decide, Act and Review.

### 2. Technologies Used

- Python
- SQLite
- Jupyter Notebook
- HTML and CSS
- Matplotlib
- Pandas
- Python unittest framework

### 3. Agent Tools

1. BankReadTool: checks bank transaction evidence.
2. LedgerWriteTool: verifies and records valid payments.
3. RegistrationTool: checks payment eligibility.

### 4. Demonstration Cases

The system demonstrates:
- Successful payment verification.
- Payments below the demonstration threshold.
- Student and transaction mismatches.
- Pending bank transactions.
- Missing bank evidence.
- Duplicate payment prevention.

### 5. Performance Evaluation

The experiment used 200 synthetic cases.

The traditional polling interval was 240 minutes.
The faster polling interval was 5 minutes.

| Metric | 240-minute checks | 5-minute checks |
|---|---:|---:|
| Mean wait | 116.33 min | 2.53 min |
| Median wait | 118.95 min | 2.42 min |
| 95th percentile | 226.84 min | 4.78 min |

The estimated reduction in mean waiting time was
97.83%.

The experiment also used 20 random seeds
and bootstrap confidence intervals.

### 6. Testing

Automated tests run: 8
Failures: 0
Errors: 0

Overall test result: PASSED

Database integrity: ok

### 7. Security and Ethical Considerations

- Bank evidence is checked before a payment is posted.
- Duplicate transaction references are prevented.
- Currency, amount and student identity are verified.
- Uncertain cases can be sent for human review.
- Audit records are maintained.
- The system uses fictional data.
- The demonstration threshold is 50%, not an official University of Ghana policy.
- The system is not connected to actual university or bank services.

### 8. Limitations

This is a local educational prototype. It does not include
production authentication, CSRF protection, real bank integration,
or a live university registration system.

The performance experiment uses simulated settlement times and
does not measure actual institutional processing delays.

### 9. Conclusion

The project demonstrates how an AI agent can support fee
reconciliation by checking evidence, preventing duplicate postings,
identifying uncertain cases and supporting registration decisions.

Human review remains important when payment evidence is conflicting
or incomplete.

---
Generated: 2026-12-29 13:53
