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

- **Lần chạy đầu:** chọn **Tạo quản trị viên đầu tiên**, nhập họ tên, email và mật khẩu từ 8 ký tự trở lên, rồi tạo tài khoản quản trị đầu tiên.
- **Tạo thêm admin:** khi đã đăng nhập bằng admin, chọn **Thêm quản trị viên**, nhập họ tên, email, mật khẩu từ 8 ký tự trở lên và xác nhận mật khẩu.
- **Admin:** có các mục **Sách**, **Mượn trả**, **Thành viên**, **Báo cáo**, **Thêm quản trị viên**. Admin quản lý catalog, thành viên và giao dịch tại quầy.
- **Reader:** chọn **Tạo tài khoản độc giả** ở màn hình đăng nhập; nhập họ tên, email, mật khẩu từ 8 ký tự trở lên và xác nhận mật khẩu. Mỗi lần đăng ký tạo một hồ sơ thành viên mới. Reader có thể tìm sách, mượn sách và xem **Lịch sử mượn**.
- **Sign out:** đăng xuất để đổi tài khoản.

Mỗi mục ở thanh bên mở ngay trong cửa sổ chính, và mục đang mở được tô sáng. Nội dung đang nhập dở ở một mục được giữ lại khi chuyển sang mục khác, cho đến khi đăng xuất.

Email là thông tin đăng nhập lưu trong máy; ứng dụng không gửi email xác minh. Liên hệ thành viên được chỉnh trong **Thành viên** không đổi thông tin đăng nhập của reader.

## 3. Tác vụ thường dùng

### Quản lý sách (admin)

1. Ở **Sách**, nhập từ khóa vào ô **Tìm kiếm** để tìm theo tên sách, tác giả, ISBN hoặc thể loại; **Bỏ lọc** hiện lại toàn bộ catalog.
2. Chọn **Thêm**, nhập **Tên sách** và **Tác giả** (bắt buộc); **ISBN** và **Thể loại** là tùy chọn. Sách có nhiều tác giả thì ngăn cách bằng dấu phẩy, ví dụ `David Thomas, Andrew Hunt`. Nhập **Số cuốn** thư viện có (1–100). Chọn **Lưu**; thanh trạng thái hiện các **Mã cuốn** mới.
3. Chọn dòng sách rồi **Sửa** để cập nhật. Có thể double-click vào một dòng dữ liệu để mở form sửa. Sửa chữ hoa, chữ thường trong tên tác giả sẽ áp dụng cho mọi sách của tác giả đó; đổi sang tên khác chỉ áp dụng cho sách đang sửa.
4. Chọn dòng rồi **Xóa**. Xác nhận trong hộp thoại để xóa. Sách có lịch sử mượn không thể bị xóa.
5. Mỗi dòng là một đầu sách. Cột **Còn/Tổng** cho biết số cuốn đang có sẵn trên tổng số cuốn.
6. Chọn dòng sách rồi **Các cuốn** để xem mã từng cuốn và người đang mượn. **Thêm cuốn** khi thư viện có thêm cuốn của sách đó, **Xóa cuốn** khi một cuốn không còn. Không xóa được cuốn cuối cùng hoặc cuốn có lịch sử mượn. Chọn **Quay lại** để về danh sách sách.
7. Hai sách không được trùng ISBN. Nếu ứng dụng báo trùng, hãy thêm cuốn vào sách đã có.

### Quản lý thành viên (admin)

1. Mở **Thành viên**.
2. Dùng **Tìm kiếm** để tìm theo ID hoặc một phần tên; dùng **Bỏ lọc** để xóa bộ lọc.
3. Dùng **Thêm** để tạo hồ sơ với **Họ tên** bắt buộc; email và phone có thể để trống. Chọn dòng và **Sửa** để cập nhật.
4. **Xóa** yêu cầu xác nhận. Hồ sơ gắn với tài khoản reader hoặc có lịch sử mượn sẽ không xóa được.

Đăng ký reader từ màn hình sign-in sẽ tự tạo tài khoản đăng nhập và hồ sơ thành viên liên kết. Không cần tạo hồ sơ thứ hai cho reader đó.

### Mượn, trả và xem lịch sử (admin)

1. Mở **Mượn trả**. Nhập **Mã cuốn**, **Mã thành viên** và **Hạn trả (YYYY-MM-DD)**; ngày đến hạn mặc định là 14 ngày sau ngày hiện tại.
2. Chọn **Cho mượn**. Mã khoản mượn xuất hiện ở trường **Mã mượn**, danh sách lịch sử cập nhật. Cuốn đang được mượn không thể checkout lần nữa, nhưng cuốn khác của cùng sách thì được.
3. Khi sách được trả tại quầy, nhập **Mã mượn** rồi chọn **Nhận trả**. Lịch sử đổi trạng thái sang **Đã trả**.
4. Danh sách hiển thị trạng thái **Đang mượn**, **Quá hạn** hoặc **Đã trả**.

### Mượn và xem khoản mượn của reader

1. Ở **Sách**, tìm và chọn một sách đang sẵn có.
2. Chọn **Mượn sách** và xác nhận. Hạn trả là 14 ngày sau ngày mượn. Ứng dụng chọn một cuốn còn sẵn. Mỗi reader chỉ tự mượn một cuốn của cùng một sách.
3. Mở **Lịch sử mượn** để xem sách, ngày mượn, hạn trả, ngày trả và trạng thái. Reader trả sách trực tiếp tại quầy; nhân viên ghi nhận bằng **Nhận trả**.

### Dashboard, báo cáo và CSV (admin)

1. Mở **Báo cáo** để xem số **Sách**, **Thành viên**, **Lượt mượn**, **Đang mượn**, **Quá hạn**, **Đã trả** và bảng lịch sử.
2. Số liệu tự cập nhật mỗi lần mở **Báo cáo**. Chọn **Làm mới** để tải lại khi đang ở trang này.
3. Chọn **Xuất CSV**, chọn nơi lưu và tên file. Tên cột và trạng thái trong file CSV giữ tiếng Anh. CSV có mười cột: Loan ID, Book ID, Copy ID, Book title, Member ID, Member name, Checkout date, Due date, Return date, Status. Excel có thể mở trực tiếp file CSV.

### Gõ tiếng Việt

Các ô họ tên, tên sách và tìm kiếm dùng được bộ gõ tiếng Việt. Ô email và mật khẩu luôn nhận đúng phím đã bấm, kể cả khi bộ gõ tiếng Việt có sẵn của Windows đang bật.

## 4. Lưu ý dữ liệu

Accounts, books, authors, copies và loans dùng chung một cơ sở dữ liệu SQLite theo tài khoản Windows. Đây là ứng dụng desktop lưu cục bộ, không đồng bộ giữa nhiều máy. Đóng ứng dụng không xóa dữ liệu. Sao lưu file `library.db` khi cần giữ hoặc chuyển dữ liệu; tránh sửa file trực tiếp khi ứng dụng đang chạy.

Khi mở thư viện của phiên bản cũ, ứng dụng tự chuyển dữ liệu một lần. Mỗi dòng sách cũ thành một cuốn với **Mã cuốn** bằng mã sách cũ. Dòng tác giả được tách thành từng tên tại dấu phẩy hoặc dấu chấm phẩy. Trước mỗi bước, bản cũ được giữ ở cùng thư mục trong file `library-before-copies.db` hoặc `library-before-authors.db`. Dòng ghi “et al.” không có tên các tác giả còn lại, nên hãy dùng **Sửa** để nhập đủ. Hãy đóng mọi cửa sổ của phiên bản cũ trước khi mở phiên bản mới.
