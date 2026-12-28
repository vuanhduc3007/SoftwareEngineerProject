# Sprint 3 review · Weeks 14–15

| WBS | Outcome | Evidence |
|---|---|---|
| 3.1 | Dashboard totals, report rows and refresh | [Report tests](../tests/test_reports.py) |
| 3.2 | Export complete loan history with nine columns | [CSV tests](../tests/test_exports.py) |
| 3.3 | Integrated workflows exposed a missing warning on protected book deletion | [Regression record](test-3.3.md), a3ef0f5 |
| 3.4 | Protected deletion now shows an error. Restart checks preserve history. | [Fix notes](test-3.4.md), 73d4347 |
| 3.5 | Vietnamese user guide and timed demonstration script | [Documentation criteria](specs/sprint-3-wbs-3.5.md), 407249a and 22fd4e7 |

## Scope and evidence

Commit 73d4347 also introduced reader registration, role permissions, self-checkout and the desktop launcher. These extend the original defect-fix scope. The account and role specifications document that delivered behavior retrospectively.

The earlier documentation runner skipped 11 GUI tests. The Windows follow-up ran all 35 tests including three new catalog cases. The [matrix](traceability-matrix.md) distinguishes measured results from acceptance scenarios that still need a manual check.

## Before hand-in

- Rehearse the [demo](demo-guide.md) with fictitious records. Record elapsed time and any differences from the guide.
- Confirm Vietnamese search expectations and accepted date formats with the group.
- For future changes, review criteria before coding, then link the implementation and test evidence in the same change request.

