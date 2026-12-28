# Sprint 2 review · Weeks 12–13

**Goal** — connect the catalog to members and preserve borrowing history.

| WBS | Delivered behavior | Evidence |
|---|---|---|
| 2.1 | Add, edit and search members by name or ID | 1f5328f, a732ea9, 3ff3909 and [member tests](../tests/test_members.py) |
| 2.2 | Validate borrower, availability and due date before checkout | 17699ed and [loan tests](../tests/test_loans.py) |
| 2.3 | Process a return once and release the book | 17699ed |
| 2.4 | Derive statuses and filter history by book or member | 17699ed |
| 2.5 | Repair Members navigation, add member deletion and rename Loans to Checkout | fe94af2 and [integration notes](test-2.5.md) |

### Findings and follow-up

The member and loan commits include criteria, implementation and tests together. Git cannot establish their internal authoring order. The integration note confirms the member and loan test groups ran but gives no historical test count.

The current build still needs Vietnamese case-insensitive search reviewed under MS-02. Confirm the accepted date formats for CO-01. Keep the later reader account rules separate from the original member workflow.

[Member specification](specs/002-member-management.md) · [Loan specification](specs/003-loan-management.md) · [Test matrix](traceability-matrix.md)

