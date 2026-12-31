# Requirements traceability matrix

## Verification record

On Windows, Python with Tkinter ran `py -m unittest discover -s tests` with PYTHONPATH set to src. The follow-up on main at 58270ef plus the three added catalog checks ran **35 tests, 35 passed, 0 skipped**. The tests use temporary databases. Tkinter tests replace blocking dialogs, so they do not verify layout or a full manual demonstration.

## [Books](specs/001-book-management.md)

[Book repository](../src/library_management/books.py) and [application](../src/library_management/app.py) · [Book search tests](../tests/test_books.py) · [Regression tests](../tests/test_regression.py)

| Criteria | Implementation | Automated evidence |
|---|---|---|
| FR-01, AC-01 | _save_book | test_full_workflow_persists_and_exports_after_restart |
| FR-01, FR-05, AC-02 | BookForm._save | test_book_required_fields |
| FR-02, AC-03, AC-04 | update_book, _delete_book | test_book_edit_search_and_delete |
| FR-03, AC-05 | list_books | test_search_ignores_case_in_all_fields_including_vietnamese covers all four fields. test_book_edit_search_and_delete covers the search screen. |
| FR-03, FR-05, AC-06 | _load_books | test_book_search_without_matches |
| FR-04, AC-07 | connection_scope | test_full_workflow_persists_and_exports_after_restart |
| FR-02, AC-08 | _delete_book | test_cancel_book_deletion |
| FR-02, FR-05, AC-09 | _delete_book | test_book_with_loan_history_shows_error_when_deleted and test_returned_book_history_survives_delete |

## [Members](specs/002-member-management.md)

[Member repository](../src/library_management/members.py) · [Member tests](../tests/test_members.py) and [regression tests](../tests/test_regression.py)

| Criteria | Implementation | Evidence and limits |
|---|---|---|
| MC-01, MC-03 | add_member | test_add_member_trims_and_persists_values and test_add_member_allows_blank_optional_contact_values. test_registered_reader_has_blank_phone covers reader sign-up. |
| MC-02 | _clean_details | test_add_member_rejects_missing_or_blank_name |
| ME-01 | update_member | test_update_member_trims_and_persists_values_without_duplicate |
| ME-02 | _clean_details | test_update_member_rejects_blank_name_without_changing_record |
| ME-03 | update_member | test_update_member_returns_false_for_missing_id_without_creating_record |
| MS-01 | search_members | test_search_members_by_integer_or_string_id_returns_member_details |
| MS-02 | search_members | test_search_members_by_partial_name_case_insensitively and test_search_members_ignores_case_of_vietnamese_letters |
| MS-03, MS-04 | search_members | test_search_members_returns_empty_for_blank_or_unmatched_query and test_search_members_treats_like_wildcards_as_literal_text |
| MD-01 | delete_member | test_member_with_loan_history_cannot_be_deleted covers loans. Also try a new reader with no loans and verify its member remains. |
| MD-02 | delete_member | Manual check pending. Delete a disposable unlinked member and search by its ID. Expect no match. |

## [Loans](specs/003-loan-management.md)

[Loan repository](../src/library_management/loans.py) · [Loan tests](../tests/test_loans.py) · [Regression tests](../tests/test_regression.py) · [Report tests](../tests/test_reports.py)

| Criteria | Implementation | Evidence and limits |
|---|---|---|
| CO-01 | checkout_copy | test_checkout_creates_active_loan_and_copy_is_unavailable |
| CO-02, CO-03, CO-04 | checkout_copy | test_checkout_rejects_missing_member_copy_and_duplicate_active_loan and test_unavailable_book_cannot_be_checked_out_again |
| CO-05 | _loan_dates, _normalize_date | test_checkout_rejects_missing_invalid_and_past_due_dates. The separate Python 3.15 probe accepted 20300102. |
| RT-01, RT-02, RT-03 | return_loan, return_copy | test_return_updates_loan_and_makes_copy_available_once and test_return_copy_uses_active_loan |
| LH-01, LH-02, LH-03, LH-04 | list_loans, loan_status | test_history_includes_status_and_filters, test_edited_names_appear_in_loan_history and test_dashboard_and_report_match_saved_records cover filters, statuses and sample ordering. |

## [Reports](specs/004-dashboard-reports.md) and [CSV](specs/005-csv-export.md)

[Reports](../src/library_management/reports.py) · [Export](../src/library_management/exports.py) · [Report tests](../tests/test_reports.py) · [CSV tests](../tests/test_exports.py) · [Regression tests](../tests/test_regression.py)

| Criteria | Implementation | Evidence |
|---|---|---|
| RP-01 | dashboard_counts | test_empty_dashboard_and_report |
| RP-02 | loan_report, dashboard_counts | test_dashboard_and_report_match_saved_records |
| RP-03 | LoanPage._refresh_history | test_reports_match_saved_records_and_export |
| CSV-01 | export_loan_history | test_export_writes_expected_fields_for_each_status |
| CSV-02 | export_loan_history | test_export_preserves_vietnamese_text_commas_quotes_and_newlines and [Excel check](test-3.3.md) |
| CSV-03 | LoanPage._export_csv | test_export_handles_empty_history_cancel_and_unwritable_file |
| CSV-04 | export_loan_history | test_export_replaces_an_existing_file |

## [Accounts](specs/006-authentication.md) and [permissions](specs/007-role-based-access.md)

[Accounts](../src/library_management/accounts.py) · [Forms](../src/library_management/signin.py) · [Application](../src/library_management/app.py) · [Account tests](../tests/test_accounts.py) · [Regression tests](../tests/test_regression.py)

| Criteria | Implementation | Evidence and limits |
|---|---|---|
| AUTH-01, RB-01 | Accounts.register, _new_admin | test_admin_registration_and_invalid_credentials covers a second admin. Check first-launch setup on an empty test profile. |
| AUTH-02, AUTH-04 | AccountForm.submit, Accounts.login | test_reader_access_and_private_history covers registration, sign-out and re-login. Check a pre-existing contact email separately. |
| AUTH-03 | Accounts.register, AccountForm.submit | test_admin_registration_and_invalid_credentials covers duplicate and invalid email. test_password_needs_eight_characters and test_name_is_required_and_has_at_most_100_characters cover both limits. Manually exercise confirmation mismatch. |
| RB-02, RB-05 | Accounts.require | test_reader_access_and_private_history checks restricted callbacks and signed-out borrowing. |
| RB-03, RB-04 | _borrow, _my_loans | test_reader_access_and_private_history checks ownership and isolation. test_reader_loan_is_due_in_14_days covers cancellation and the due date. |

## [Interface and sample data](specs/008-user-interface.md)

[Theme](../src/library_management/theme.py) · [Widgets](../src/library_management/widgets.py) · [Dialogs](../src/library_management/dialogs.py) · [Input method](../src/library_management/ime.py) · [Application](../src/library_management/app.py) · [Sample data](../src/library_management/sample_data.py) · [Interface tests](../tests/test_interface.py) · [Sample data tests](../tests/test_sample_data.py)

| Criteria | Implementation | Evidence and limits |
|---|---|---|
| UI-01 | _build_sidebar | test_sidebar_matches_role |
| UI-02 | _refresh_totals | test_totals_match_role |
| UI-03 | DataChanged event, _refresh_catalog | test_totals_follow_changes_on_other_pages |
| UI-04 | StatCards, LoanPage._refresh_history | test_reports_totals_are_separate_and_match_rows and test_reports_match_saved_records_and_export |
| UI-05 | DataTable.STATUS_COLORS | test_status_is_text_with_supporting_color |
| UI-06 | DataTable.set_rows | test_empty_message_appears_only_without_rows |
| UI-07 | RoundedButton, NavItem | test_buttons_work_from_the_keyboard and test_return_on_cancel_does_not_delete |
| UI-08 | theme colors | test_text_contrast |
| UI-09 | fit_window, DataTable._fit_columns, enable_high_dpi | test_pages_fit_screen_and_show_every_column. Before the pages moved into the main window, Linux screenshots at 1366×768, at minimum size and at 150% showed no clipping. Sharpness on Windows needs a manual check. |
| UI-10 | app.py, signin.py, dialogs.py, DataTable.STATUS_LABELS | test_windows_are_in_vietnamese, test_messages_are_in_vietnamese and test_message_dialogs |
| UI-11 | configure_input | test_only_fields_without_vietnamese_words_take_exact_keys and test_focus_configures_the_input_method. Check the visible result with a Vietnamese keyboard on Windows. |
| UI-12 | configure_input, RoundedEntry.exact_keys | Same tests and manual check as UI-11. |
| UI-13 | Page, _show_page, NavItem.set_current | test_pages_open_in_the_main_window and test_copies_page_returns_to_the_catalog |
| UI-14 | _open_page, _show_page | test_pages_keep_input_and_show_current_data and test_hidden_page_gets_no_keys |
| SD-01 | add_sample_data | test_fills_empty_library_and_keeps_accounts |
| SD-02 | add_sample_data | test_changes_nothing_when_a_book_or_member_exists |
| SD-03 | BOOKS, MEMBERS | test_sample_records_are_placeholders_with_valid_isbns |

## [Book copies and third normal form](specs/009-book-copies-3nf.md)

[Schema and upgrade](../src/library_management/database.py) · [Book repository](../src/library_management/books.py) · [Loan repository](../src/library_management/loans.py) · [Application](../src/library_management/app.py) · [Copy and upgrade tests](../tests/test_copies.py) · [Interface tests](../tests/test_interface.py)

| Criteria | Implementation | Evidence and limits |
|---|---|---|
| NF-01 | initialize_database | test_book_details_are_stored_once. Authors are covered by AU-01. |
| NF-02 | UNIQUE_ISBN, BookRepository._write | test_isbn_identifies_one_book |
| NF-03 | list_loans | test_one_edit_reaches_every_copy_and_loan |
| CP-01 | BookForm, add_book | test_number_of_copies and test_book_form_asks_for_number_of_copies |
| CP-02 | SELECT_BOOKS, _load_books | test_copies_page and test_reader_sees_a_book_while_a_copy_is_free |
| CP-03 | CopyPage, list_copies | test_copies_page |
| CP-04, CP-05 | add_copy, delete_copy | test_add_and_delete_copies and test_copies_page |
| CP-06 | delete_book | test_delete_book_with_copies |
| CP-07 | checkout_copy | test_desk_lends_the_copy_with_the_given_code |
| CP-08 | borrow_book | test_reader_gets_the_lowest_free_copy and test_reader_sees_a_book_while_a_copy_is_free. A separate probe with four simultaneous borrowers and two copies found no double loan in 100 rounds. |
| CP-09 | loan_report, export_loan_history | test_copies_page, test_full_workflow_persists_and_exports_after_restart and test_export_writes_expected_fields_for_each_status |
| CP-10 | _open_copies | test_reader_access_and_private_history |
| MG-01 | _separate_copies | test_upgrade_keeps_codes_loans_and_accounts and test_upgraded_library_has_the_same_tables_as_a_new_one |
| MG-02, MG-03 | _separate_copies | test_upgrade_keeps_codes_loans_and_accounts |
| MG-04 | _separate_copies | test_upgrade_saves_the_old_library_once and test_failed_upgrade_leaves_the_library_unchanged |

The suite for this change ran 72 tests on Linux with Python 3.12 and on Windows with Python 3.13, all passed.

## [Books with several authors](specs/010-authors.md)

[Author names](../src/library_management/authors.py) · [Schema and upgrade](../src/library_management/database.py) · [Book repository](../src/library_management/books.py) · [Application](../src/library_management/app.py) · [Author tests](../tests/test_authors.py) · [Copy and upgrade tests](../tests/test_copies.py) · [Interface tests](../tests/test_interface.py) · [Sample data tests](../tests/test_sample_data.py)

| Criteria | Implementation | Evidence and limits |
|---|---|---|
| AU-01 | AUTHOR_TABLES | test_authors_have_their_own_tables |
| AU-02 | split_authors, BookForm | test_names_are_split_at_separators_but_not_suffixes, test_order_is_kept_and_repeats_are_ignored and test_book_form_takes_several_authors |
| AU-03 | split_authors | test_names_are_split_at_separators_but_not_suffixes |
| AU-04 | link_authors | test_stored_author_is_reused |
| AU-05 | link_authors | test_order_is_kept_and_repeats_are_ignored |
| AU-06 | add_book, update_book, BookForm._save | test_names_are_split_at_separators_but_not_suffixes, test_book_form_takes_several_authors and test_book_required_fields |
| AU-07 | SELECT_BOOKS, list_books | test_search_finds_any_author |
| AU-08 | link_authors | test_edit_replaces_authors_of_one_book |
| AU-09 | link_authors | test_correcting_letter_case_reaches_every_book |
| AU-10 | delete_unused_authors, delete_book | test_edit_replaces_authors_of_one_book, test_deleting_a_book_removes_only_unused_authors and test_refused_isbn_adds_no_author |
| MA-01 | _separate_authors | test_upgrade_splits_authors_and_keeps_everything_else |
| MA-02 | _upgrade | test_upgrade_saves_the_old_library_once and test_failed_upgrade_leaves_the_library_unchanged. A separate probe opened old libraries from four processes at once, 60 times, with no error. |
| MA-03 | UPGRADES | test_upgrade_saves_the_old_library_once in the copy tests |
| SD-04 | BOOKS | test_sample_books_name_every_author |

The full suite ran 86 tests on Linux with Python 3.12 and on Windows with Python 3.13, all passed. In Linux screenshots the book form fits at 1366×768. The catalog cuts long author lists at the column edge. Dragging the edge of the heading shows the rest, and Edit shows every name.

## Checking the tests

Fifteen rules were broken one at a time in a copy of the code. The first check caught 12. It missed the password length and name length in AUTH-03 and the 14-day due date in RB-03. Three tests were added: test_password_needs_eight_characters, test_name_is_required_and_has_at_most_100_characters and test_reader_loan_is_due_in_14_days. A second check caught all 15. The suite now has 89 tests. All passed on Linux with Python 3.12 and on Windows with Python 3.13.

## Documentation

[WBS 3.5](specs/sprint-3-wbs-3.5.md) maps UG-01–UG-07 and DM-01–DM-05 to the [user guide](user-guide.md) and [demo](demo-guide.md). The Windows test run validates the exercised application behavior. Timing and clarity need a human rehearsal.

