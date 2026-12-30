# Kịch bản demo và đánh giá cuối kỳ

**Sprint 3 · WBS 3.5 · Phụ trách: Vũ Anh Đức**

Kịch bản này đáp ứng các yêu cầu DM-01–DM-05 trong [specification WBS 3.5](specs/sprint-3-wbs-3.5.md).

## Mục tiêu

Trình bày một luồng thư viện hoàn chỉnh: quản lý catalog và thành viên, checkout/trả sách, xem dashboard và xuất lịch sử ra CSV.

## Chuẩn bị trước buổi demo

- Dùng Windows, Python 3.10 trở lên; xác nhận Tkinter mở được.
- Khởi chạy `Library Management System.pyw` hoặc chạy lệnh trong [hướng dẫn sử dụng](user-guide.md).
- Đăng nhập bằng admin đã được tạo. Nếu đây là lần chạy đầu, hoàn tất **Tạo quản trị viên đầu tiên** trước buổi trình bày.
- Nếu thư viện chưa có sách và member, có thể nạp dữ liệu mẫu theo mục **Sample data** trong [README](../README.md).
- Kiểm tra catalog có ít nhất một sách có thể dùng demo. Chọn sách, mở **Các cuốn** và ghi lại **Mã cuốn**. Nếu cần dữ liệu mới, tạo sách test từ **Thêm**.
- Tạo một hồ sơ member test trong **Thành viên** và ghi **Mã thành viên**. Không dùng thông tin cá nhân thật.
- Chuẩn bị thư mục xuất CSV có quyền ghi. Đóng file CSV cũ trong Excel nếu sẽ ghi lại cùng đường dẫn.
- Không dựa vào ID cố định: ID được cấp theo dữ liệu hiện có trên máy demo.

## Luồng demo khoảng 6–8 phút

| Thời gian | Thao tác | Điều cần nói / kết quả mong đợi |
|---|---|---|
| 0:00–0:45 | Nêu mục tiêu, stack và cách chạy app. | Ứng dụng desktop Python/Tkinter, dữ liệu cục bộ SQLite; tài khoản admin và reader có quyền riêng. |
| 0:45–1:45 | Trên **Sách**, tìm sách theo title hoặc author, chọn **Bỏ lọc**. | Catalog tìm kiếm được; **Bỏ lọc** đưa danh sách về trạng thái đầy đủ. |
| 1:45–2:30 | **Thêm** một sách test với title, hai tác giả cách nhau bằng dấu phẩy và 2 cuốn; cho thấy form từ chối trường bắt buộc trống nếu tiện. | Thêm sách, kiểm tra dữ liệu bắt buộc; ghi lại **Mã cuốn** mới nếu dùng sách này cho checkout. |
| 2:30–3:15 | Mở **Thành viên**, tìm member test theo ID/tên hoặc tạo bằng **Thêm**. | Hồ sơ có ID để liên kết với giao dịch; member có lịch sử mượn được bảo vệ khỏi xóa nhầm. |
| 3:15–4:15 | Mở **Mượn trả**, nhập **Mã cuốn**, **Mã thành viên**, **Hạn trả**; chọn **Cho mượn**. | Loan được tạo và hiển thị trong history; trạng thái ban đầu là **Đang mượn**. |
| 4:15–5:00 | Mở **Báo cáo**, chỉ ra dashboard và dòng loan vừa tạo; chọn **Làm mới** nếu cần. | Tổng sách, thành viên, lượt mượn và các trạng thái được tính từ dữ liệu đã lưu. |
| 5:00–5:45 | Từ **Báo cáo**, chọn **Xuất CSV**, lưu file rồi mở bằng Excel nếu đã chuẩn bị. | File có thông tin sách, member, ngày mượn/hạn trả/ngày trả và status; tên tiếng Việt được hỗ trợ. |
| 5:45–6:30 | Quay lại **Mượn trả**, dùng **Mã mượn** để chọn **Nhận trả**. Sau đó mở **Báo cáo** và chọn **Làm mới**. | Lượt mượn đổi sang **Đã trả**; lịch sử vẫn còn để báo cáo. |
| 6:30–7:00 | Kết luận và nêu phần tiếp theo. | Sprint 3 hoàn tất dashboard/report/CSV và tích hợp; các chức năng tiếp theo theo kế hoạch bàn giao môn học. |

## Nhánh dự phòng

- **Không có sách sẵn:** tạo sách test ở **Sách** trước, rồi dùng ID vừa hiện.
- **Không có member test:** tạo trong **Thành viên** trước khi checkout. Không dùng email reader đã đăng ký để tạo hồ sơ thứ hai.
- **Sách đang được mượn:** chọn cuốn khác hoặc trả khoản mượn test cũ trước.
- **CSV không lưu được:** chọn thư mục khác và đóng CSV nếu đang mở trong Excel; app sẽ báo lỗi và cho thử lại.
- **Không muốn thay đổi dữ liệu dùng chung:** chuẩn bị máy/tài khoản Windows demo riêng và database riêng trước buổi trình bày.

## Sau buổi demo

Nếu dùng database demo riêng, giữ lại file CSV và database cùng mã nguồn theo yêu cầu môn học. Nếu dùng dữ liệu chung của nhóm, không xóa sách/member có lịch sử mượn; có thể để nguyên loan test đã trả để minh họa trạng thái **Đã trả**.
