# Local accounts

Retrospective specification for the account extension in 3.4.

## User story

As a reader, I want my own account so I can sign in again and see my loans.

## Acceptance criteria

| ID | Given / When | Expected result |
|---|---|---|
| AUTH-01 | Launch without an administrator. | Offer first-admin setup. Require an authenticated administrator for subsequent admin creation. |
| AUTH-02 | Register a reader with a trimmed name, valid email and matching password confirmation. | Create a reader and a new linked member together. Never claim a pre-existing member by contact email. |
| AUTH-03 | Submit an empty or over-100-character name, invalid or duplicate email, blank or short password, or mismatched confirmation. | Reject the registration without creating extra accounts or members. Passwords require at least eight characters. |
| AUTH-04 | Sign in with email and password, then sign out. | Ignore surrounding email spaces and email case. Reject invalid credentials. Sign-out clears the session and closes child windows. |

## Boundaries and verification

Email is a local identifier without inbox verification. Password confirmation belongs to the form. The account repository stores a separate salt and derived digest. Editing Members leaves the account email unchanged.

See the [test matrix](../traceability-matrix.md) for implementation and evidence.

