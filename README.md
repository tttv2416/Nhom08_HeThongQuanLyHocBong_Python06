# Hệ thống quản lý học bổng

## Chạy ứng dụng

Mở terminal tại thư mục chứa `main.py`, sau đó chạy:

```bash
python main.py
```

Ở lần chạy đầu tiên, ứng dụng yêu cầu tạo mật khẩu quản trị viên ngay trên màn hình khởi tạo. Mật khẩu được lưu dưới dạng PBKDF2 hash trong `data/tai_khoan.json`; ứng dụng không dùng mật khẩu mặc định viết cứng trong mã nguồn.

## Vai trò

- **Quản trị viên:** quản lý tài khoản, cấp mã kích hoạt hàng loạt, xem và sửa sinh viên/học bổng, hồ sơ, báo cáo.
- **Cán bộ CTSV:** quản lý sinh viên và học bổng, nộp/xếp hạng hồ sơ, xem báo cáo.
- **Hội đồng duyệt:** xem dữ liệu, xem báo cáo và phê duyệt/từ chối hồ sơ.
- **Sinh viên:** dùng mã kích hoạt riêng để tự đặt tên đăng nhập và mật khẩu; xem GPA/điểm rèn luyện của chính mình, học bổng và hồ sơ; tự đổi mật khẩu.

Các trang chức năng được nhúng trong cửa sổ chính. Quyền được kiểm tra ở cả giao diện và service nghiệp vụ.

## Đăng ký sinh viên bằng mã dùng một lần

1. Quản trị viên nhập danh sách sinh viên như thường lệ ở trang **Sinh viên**.
2. Mở **Quản lý tài khoản** → **Tạo mã kích hoạt hàng loạt**. Ứng dụng tạo một mã ngẫu nhiên riêng cho mỗi sinh viên chưa có tài khoản; mã có hạn 14 ngày. Cấp lại mã sẽ vô hiệu mã chưa dùng trước đó.
3. File CSV xuất ra chứa mã rõ để quản trị viên gửi riêng cho từng sinh viên qua email trường hoặc cổng học tập chính thức. Ứng dụng không tự gửi email; hãy bảo vệ và xóa file sau khi phân phối.
4. Sinh viên chọn **Đăng ký bằng mã kích hoạt**, nhập mã SV cùng mã được cấp, rồi tự đặt tên đăng nhập và mật khẩu. Chỉ mã SV không thể tạo tài khoản.
5. Quản trị viên có thể xem tên sinh viên, hạn dùng và trạng thái mã; ứng dụng không hiển thị mã băm để tránh nhầm với mã kích hoạt gốc.

Mã kích hoạt chỉ được lưu dạng băm trong `data/ma_kich_hoat.json`; mã rõ chỉ xuất hiện trong file CSV để phân phối và không thể xem lại trong ứng dụng. Tên đăng nhập phải gồm 3–30 ký tự chữ thường không dấu, số, `_` hoặc `.`; mật khẩu tối thiểu 6 ký tự.

Nút **Đăng xuất** ở thanh bên quay lại màn hình đăng nhập. Đóng cửa sổ chính sẽ thoát ứng dụng.

## Khu vực sinh viên

Trang **Tổng quan** của sinh viên chỉ hiển thị GPA và điểm rèn luyện của tài khoản đang đăng nhập, kèm biểu đồ mức điểm và xếp loại; không hiển thị điểm của sinh viên khác. Đây là ảnh chụp điểm hiện tại, ứng dụng chưa lưu lịch sử điểm theo thời gian.

Trang **Tài khoản của tôi** hiển thị tên đăng nhập và cho phép đổi mật khẩu sau khi xác nhận mật khẩu hiện tại. Trang **Quản lý tài khoản** vẫn chỉ dành cho quản trị viên.

## Xét duyệt học bổng có giải thích

Trong **Học bổng**, cán bộ có thể thiết lập ba trọng số GPA, điểm rèn luyện và điểm môn thấp nhất; tổng phải bằng 100%. Điểm từng tiêu chí được chuẩn hóa về thang 100:

```text
Điểm xét = GPA / 4 × trọng số GPA
         + điểm rèn luyện / 100 × trọng số rèn luyện
         + điểm môn thấp nhất / 10 × trọng số môn
```

Hệ thống lọc điều kiện tối thiểu trước, sau đó xếp hồ sơ đủ điều kiện theo điểm xét giảm dần. Bảng hồ sơ lưu điểm tổng, điểm thành phần, thứ hạng và lý do không đạt để cán bộ/hội đồng kiểm tra được kết quả; cùng điểm thì phân định theo GPA, điểm rèn luyện, điểm môn thấp nhất rồi mã sinh viên. Trọng số mặc định: học tập 60/25/15, vượt khó 50/20/30, doanh nghiệp 50/25/25; cán bộ có thể điều chỉnh theo thể lệ từng học bổng.

Có thể đánh dấu học bổng bắt buộc minh chứng. Hồ sơ phải có tên tài liệu hoặc mã tham chiếu mới qua vòng điều kiện; ứng dụng không tự xác minh nội dung tài liệu, hội đồng vẫn chịu trách nhiệm kiểm tra và phê duyệt cuối cùng. Nút **Xuất DS đạt** xuất các hồ sơ đã được hội đồng duyệt thành CSV theo học bổng đang lọc.

Trang **Xét duyệt học bổng** nằm riêng trên thanh điều hướng cho quản trị viên, cán bộ và hội đồng. Trang này có hàng đợi Đề xuất/Dự bị, bộ lọc theo học bổng và trạng thái, thống kê suất/kinh phí, phần xem điểm và minh chứng, cùng nút phê duyệt/từ chối. Cán bộ mở trang hồ sơ để chạy xếp hạng; chỉ tài khoản vai trò **Hội đồng duyệt** được ra quyết định. Khi từ chối một hồ sơ Đề xuất, hồ sơ Dự bị có thứ hạng cao nhất được tự động chuyển lên Đề xuất.

Các trường mới được bổ sung có giá trị mặc định khi đọc JSON cũ, nên dữ liệu hiện có vẫn mở được. Chi tiết thiết kế thuật toán, kiểm thử và cách dùng nằm trong `docs/BAO_CAO_PHAN_TICH_KIEM_THU.md`.

Gói mã nguồn cập nhật được bàn giao riêng và không chứa tài khoản, mã kích hoạt, nhật ký hoặc dữ liệu sinh viên của bản gốc. Khi áp dụng vào dự án đang dùng, hãy chép mã nguồn/tài liệu mới nhưng **giữ nguyên thư mục `data/` hiện tại**.

## Dữ liệu

Các file JSON và nhật ký nằm trong thư mục `data/`, cùng vị trí với ứng dụng. Khi đóng gói bằng PyInstaller, cấu hình hiện tại lưu dữ liệu cạnh file `.exe`.

`data/ho_so_cu.json` là dữ liệu theo schema cũ; ứng dụng hiện dùng `data/ho_so.json`. Hai file được giữ riêng, không tự chuyển đổi vì dữ liệu cũ thiếu một số trường cần cho xét duyệt.

Ứng dụng desktop này lưu dữ liệu trên máy đang chạy. Nếu mỗi sinh viên cài/chạy một bản riêng trên thiết bị riêng, tài khoản, hồ sơ và học bổng sẽ không tự đồng bộ; khi đó cần một ứng dụng web dùng dữ liệu tập trung.

Khi cập nhật từ phiên bản cũ, hãy thay các file mã nguồn nhưng giữ nguyên thư mục `data/` hiện có để không mất danh sách sinh viên, học bổng, hồ sơ và tài khoản.
