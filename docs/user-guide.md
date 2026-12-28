# Hướng dẫn sử dụng Library Management System

**Sprint 3 · WBS 3.5 · Phụ trách: Vũ Anh Đức**

Tài liệu này đáp ứng các yêu cầu UG-01–UG-07 trong [specification WBS 3.5](specs/sprint-3-wbs-3.5.md).

## 1. Khởi chạy

Trên Windows, mở `Library Management System.pyw` bằng cách nhấp đúp. Nếu máy chưa liên kết file `.pyw` với Python, mở PowerShell tại thư mục dự án và chạy:

```powershell
$env:PYTHONPATH = "src"
py -m library_management.app
```

Ứng dụng cần Python 3.10 trở lên, Tkinter và SQLite. Dữ liệu được lưu tại `%LOCALAPPDATA%\LibraryManagementSystem\library.db` trong tài khoản Windows hiện tại.

## 2. Tài khoản và quyền

- **Lần chạy đầu:** chọn **Set up the first admin**, nhập họ tên, email và mật khẩu từ 8 ký tự trở lên, rồi tạo tài khoản quản trị đầu tiên.
- **Tạo thêm admin:** khi đã đăng nhập bằng admin, chọn **Add admin**, nhập họ tên, email, mật khẩu từ 8 ký tự trở lên và xác nhận mật khẩu.
- **Admin:** có các mục **Books**, **Checkout**, **Members**, **Reports**, **Add admin**. Admin quản lý catalog, thành viên và giao dịch tại quầy.
- **Reader:** chọn **Create reader account** ở màn hình đăng nhập; nhập họ tên, email, mật khẩu từ 8 ký tự trở lên và xác nhận mật khẩu. Mỗi lần đăng ký tạo một hồ sơ thành viên mới. Reader có thể tìm sách, mượn sách và xem **My loans**.
- **Sign out:** đăng xuất để đổi tài khoản.

Email là thông tin đăng nhập lưu trong máy; ứng dụng không gửi email xác minh. Liên hệ thành viên được chỉnh trong **Members** không đổi thông tin đăng nhập của reader.

## 3. Tác vụ thường dùng

### Quản lý sách (admin)

1. Ở **Books**, nhập từ khóa vào ô **Search** để tìm theo title, author, ISBN hoặc category; **Clear** hiện lại toàn bộ catalog.
2. Chọn **Add**, nhập **Title** và **Author** (bắt buộc); **ISBN** và **Category** là tùy chọn. Chọn **Save**.
3. Chọn dòng sách rồi **Edit** để cập nhật. Có thể double-click vào một dòng dữ liệu để mở form sửa.
4. Chọn dòng rồi **Delete**. Xác nhận trong hộp thoại để xóa. Sách có lịch sử mượn không thể bị xóa.

### Quản lý thành viên (admin)

1. Mở **Members**.
2. Dùng **Search** để tìm theo ID hoặc một phần tên; dùng **Clear** để xóa bộ lọc.
3. Dùng **Add** để tạo hồ sơ với **Name** bắt buộc; email và phone có thể để trống. Chọn dòng và **Edit** để cập nhật.
4. **Delete** yêu cầu xác nhận. Hồ sơ gắn với tài khoản reader hoặc có lịch sử mượn sẽ không xóa được.

Đăng ký reader từ màn hình sign-in sẽ tự tạo tài khoản đăng nhập và hồ sơ thành viên liên kết. Không cần tạo hồ sơ thứ hai cho reader đó.

### Mượn, trả và xem lịch sử (admin)

1. Mở **Checkout**. Nhập **Book ID**, **Member ID** và **Due date (YYYY-MM-DD)**; ngày đến hạn mặc định là 14 ngày sau ngày hiện tại.
2. Chọn **Checkout**. Mã khoản mượn xuất hiện ở trường **Loan ID**, danh sách lịch sử cập nhật. Một sách đang được mượn không thể checkout lần nữa.
3. Khi sách được trả tại quầy, nhập **Loan ID** rồi chọn **Process return**. Lịch sử đổi trạng thái sang **Returned**.
4. Danh sách hiển thị trạng thái **Active**, **Overdue** hoặc **Returned**.

### Mượn và xem khoản mượn của reader

1. Ở **Books**, tìm và chọn một sách đang sẵn có.
2. Chọn **Borrow book** và xác nhận. Hạn trả là 14 ngày sau ngày mượn.
3. Mở **My loans** để xem sách, ngày mượn, hạn trả, ngày trả và trạng thái. Reader trả sách trực tiếp tại quầy; nhân viên ghi nhận bằng **Process return**.

### Dashboard, báo cáo và CSV (admin)

1. Mở **Reports** để xem số **Books**, **Members**, **Loans**, **Active**, **Overdue**, **Returned** và bảng lịch sử.
2. Chọn **Refresh** sau khi thay đổi dữ liệu ở cửa sổ khác.
3. Chọn **Export CSV**, chọn nơi lưu và tên file. CSV có chín cột: Loan ID, Book ID, Book title, Member ID, Member name, Checkout date, Due date, Return date, Status. Excel có thể mở trực tiếp file CSV.

## 4. Lưu ý dữ liệu

Accounts, books và loans dùng chung một cơ sở dữ liệu SQLite theo tài khoản Windows. Đây là ứng dụng desktop lưu cục bộ, không đồng bộ giữa nhiều máy. Đóng ứng dụng không xóa dữ liệu. Sao lưu file `library.db` khi cần giữ hoặc chuyển dữ liệu; tránh sửa file trực tiếp khi ứng dụng đang chạy.
