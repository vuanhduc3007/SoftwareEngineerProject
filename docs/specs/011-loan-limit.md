# Loan limit of three copies

Draft specification written before the code. It adds a rule to checkout in [spec 003](003-loan-management.md) and to borrowing in [spec 007](007-role-based-access.md). Group review is pending.

## User stories

As a librarian, I need each member to hold at most three copies at a time, so that more members can borrow.

As a reader, I need to know why a loan is refused and what to do about it.

## Rule

A member may have at most **3 open loans**. An open loan has no return date, so it is either Active or Overdue. A new loan is refused when the member already has 3 or more.

The limit counts physical copies, not titles. It is one fixed number for every member.

## Acceptance criteria

| ID | Given / When | Expected result |
|---|---|---|
| LL-01 | A member with 2 open loans takes another copy, at the desk or by self-service. | Create the loan. The member now holds 3. |
| LL-02 | A reader with 3 open loans confirms Borrow book. | Refuse, create no loan and show the message below under the title “Không thể mượn”. |
| LL-03 | An administrator uses Checkout for a member with 3 open loans. | Refuse, create no loan, show the message below under the title “Không thể cho mượn” and keep the typed values. An administrator cannot override the limit. |
| LL-04 | Some of the 3 open loans are overdue. | Count them like any other open loan and refuse. |
| LL-05 | The member has returned loans in the history. | Do not count them. |
| LL-06 | The desk has lent a member two copies of one book. | Count 2. |
| LL-07 | A member with 3 open loans returns one copy, then borrows again. | Create the loan. |
| LL-08 | One member has 3 open loans and another member borrows. | Create the loan. Each member is counted separately. |
| LL-09 | A library already has a member with more than 3 open loans, such as 5. | Open it normally and keep every loan. Refuse new loans until the member holds fewer than 3. |
| LL-10 | Two windows lend to a member with 2 open loans at the same moment. | Create one loan and refuse the other. |
| LL-11 | A loan breaks the limit and also an existing rule, such as a copy that is on loan. | Show the message of the existing rule. |

## Message

> Đang giữ 3 cuốn, tối đa là 3. Hãy trả bớt trước khi mượn thêm.

The first number is the member's real count, so it is 5 for the member in LL-09. The text suits both the reader and the desk.

## Boundaries and verification

- The limit follows the member ID. A person with a desk profile and a separate reader account has two member IDs ([spec 006](006-authentication.md)) and could hold 3 copies on each. Merging members is out of scope.
- An overdue loan uses one of the 3 places but does not block borrowing by itself. Such a rule would need its own specification.
- Borrow book stays enabled at the limit. The refusal appears after confirmation, like the existing refusals.
- Changing the limit on screen, different limits for different members, reservations and fines are out of scope.
- The database tables, the CSV and the 14-day loan period do not change. The count is calculated and never stored.

Automated tests should cover every criterion. LL-01 and LL-04 – LL-11 can be tested on the loan repository. LL-02 and LL-03 also need interface tests for the dialog and the typed values.

When the code is written, also update the [test matrix](../traceability-matrix.md), the [baseline](../requirements-and-acceptance.md), the [user guide](../user-guide.md) and the README.
