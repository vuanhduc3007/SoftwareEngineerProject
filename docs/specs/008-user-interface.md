# User interface and sample data

Specification for the interface redesign and its Vietnamese text. It changes presentation only. The rules in specs 001–007 still apply. Group review is pending.

## User stories

As a librarian, I need to see the state of the library and reach each task from one screen.

As a Vietnamese user, I need the application in my language, and I need Vietnamese typing to look and behave normally.

As a presenter, I need a library that already holds books and members without entering them by hand.

## Acceptance criteria

| ID | Given / When | Expected result |
|---|---|---|
| UI-01 | Sign in as an administrator, then as a reader. | A sidebar lists Books, Checkout, Members, Reports and Add admin for the administrator, and only Books and My loans for the reader. Both see their name, role and Sign out. Control labels match the [glossary](#glossary) and the [user guide](../user-guide.md). |
| UI-02 | Open the main window with mixed loan states. | An administrator sees totals for Books, Members, On loan and Overdue. A reader sees Books, Available, My loans and Overdue, where the last two count only their own open loans. On loan and My loans include overdue loans. |
| UI-03 | Add or delete a book or member, check out or return on any page. | The main window totals change without a manual refresh. |
| UI-04 | Open Reports. | Books, Members, Loans, Active, Overdue and Returned appear as separate totals that agree with the table (RP-02). |
| UI-05 | View loans or reader availability. | Each status is written as text. Color only supports it: Overdue is red, Returned and On loan are gray. |
| UI-06 | Open a table with no rows, or search without a match. | A message inside the table explains that it is empty. It disappears when rows return. |
| UI-07 | Use only the keyboard. | Tab reaches every button and sidebar item and shows which one has focus. Enter or Space runs it once. Enter on Cancel in a delete dialog does not delete. |
| UI-08 | Compare text with its background color. | Every text and background pair has a contrast ratio of at least 4.5:1 (WCAG AA). |
| UI-09 | Open each page and dialog on a 1366×768 display, then at its minimum size. | It fits the screen, no label, button or input is cut off, and every table column stays visible. On Windows, text is sharp at 125% and 150% scaling. |
| UI-10 | Open every page and dialog as each role, and trigger each message. | Titles, labels, buttons, column headings, statuses, status-bar text, validation errors and confirmation buttons are in Vietnamese. |
| UI-11 | On Windows, use a Vietnamese keyboard to type a name, title or search text. | The unfinished word appears at the cursor in the same font and size as finished text. |
| UI-12 | On Windows, use a Vietnamese keyboard to type an email address, a password or the number of copies. | The keys are entered exactly as pressed, so “as” does not become “á”. No password character is ever shown unmasked. |
| UI-13 | Choose Books, Checkout, Members, Reports, My loans or Copies. | The page replaces the current one inside the main window. No new window or tab opens, and the sidebar marks the current page. Back on the Copies page returns to Books. |
| UI-14 | Type on a page, open another page, then come back. | The typed values are still there until sign-out, and the page shows current data. Keys never reach a hidden page. |
| SD-01 | Run the sample data tool on a library with no books and no members. | It adds 20 books and 10 members and reports both counts. Accounts are unchanged and no loan is created. |
| SD-02 | Run the tool when any book or member exists. | It changes nothing and explains why. |
| SD-03 | Inspect the sample members. | Names are invented, email addresses use example.com, and phone numbers are placeholders. |

## Boundaries and verification

Checkout, Members, Reports, My loans and Copies first opened as separate windows. They are now pages of the main window (UI-13), because users found a new window or macOS tab for each task confusing. Book details, Add admin, confirmations and messages remain dialogs. This redesign does not change database tables, roles, validation or the CSV format. [spec 009](009-book-copies-3nf.md) changes tables and the CSV later. A dark theme and switching languages are out of scope.

Status codes in the code and the CSV headers and statuses stay in English, because [CSV-01–CSV-04](005-csv-export.md) define that file format. The Windows file chooser follows the Windows display language.

UI-11 and UI-12 come from a defect: Tk hands unfinished Vietnamese words to Windows without a font, so they appeared in a small system font and jumped when finished. The same input method was active in the password field.

UI-01–UI-08, UI-10, UI-13, UI-14 and SD-01–SD-03 are checked by automated tests. For UI-11 and UI-12, tests check which fields accept a Vietnamese input method. The visible result needs a manual check with a Vietnamese keyboard on Windows. For UI-09, a test covers window size, page size and table columns. Clipped text and sharpness need a screenshot or a manual check.

## Glossary

Specs 001–007 use the English names. The application shows the Vietnamese ones. [spec 009](009-book-copies-3nf.md) adds the names for copies.

| English name | Vietnamese label |
|---|---|
| Books, Members, Reports | Sách, Thành viên, Báo cáo |
| Checkout (page), Checkout (button), Process return | Mượn trả, Cho mượn, Nhận trả |
| My loans (page), My loans (total) | Lịch sử mượn, Tôi đang mượn |
| Add admin, Sign out, Sign in, Create reader account | Thêm quản trị viên, Đăng xuất, Đăng nhập, Tạo tài khoản độc giả |
| Set up the first admin | Tạo quản trị viên đầu tiên |
| Add, Edit, Delete, Save, Cancel | Thêm, Sửa, Xóa, Lưu, Hủy |
| Search, Clear, Refresh, Export CSV | Tìm kiếm, Bỏ lọc, Làm mới, Xuất CSV |
| Borrow book, Back | Mượn sách, Quay lại |
| Copy ID, Member ID, Loan ID, Due date | Mã cuốn, Mã thành viên, Mã mượn, Hạn trả |
| Active, Overdue, Returned | Đang mượn, Quá hạn, Đã trả |
| Available, On loan | Có sẵn, Đang mượn |
| Delete failed, Export failed | Không thể xóa, Không thể xuất |
| No books found. | Không tìm thấy sách. |

See the [test matrix](../traceability-matrix.md) for implementation and evidence.
