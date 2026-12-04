# Báo cáo phân tích và kiểm thử — Xét duyệt học bổng

## 1. Phạm vi

Bản cập nhật tập trung vào luồng xét học bổng: trước đây hồ sơ đủ điều kiện được xếp theo GPA, điểm rèn luyện và điểm môn thấp nhất theo thứ tự cố định; thao tác phê duyệt nằm trong trang hồ sơ, nên khó nhận ra như một chức năng riêng. Bản cập nhật bổ sung chấm điểm minh bạch, kiểm tra tham chiếu minh chứng, hàng đợi hội đồng độc lập, hiển thị kết quả trên Treeview và xuất danh sách đã được hội đồng phê duyệt.

Ứng dụng vẫn là Tkinter chạy cục bộ, dữ liệu JSON, có đăng nhập/phân quyền, Treeview, ScoreMeter/Canvas và thống kê. Phần cập nhật này không tự kết luận nội dung giấy tờ là hợp lệ và không thay thế quyết định của hội đồng.

## 2. Quy trình xét

1. Kiểm tra hồ sơ có trùng hay không, học bổng còn mở, sinh viên tồn tại, điểm môn nằm trong miền hợp lệ; nếu học bổng yêu cầu thì phải có tên tài liệu hoặc mã tham chiếu minh chứng.
2. Kiểm tra điều kiện cứng của học bổng: GPA tối thiểu, điểm rèn luyện tối thiểu, điểm môn thấp nhất tối thiểu và minh chứng bắt buộc.
3. Chuẩn hóa điểm về thang 100 rồi áp dụng trọng số đã khai báo:

   ```text
   Điểm xét = (GPA / 4 × trọng số GPA)
            + (ĐRL / 100 × trọng số ĐRL)
            + (môn thấp nhất / 10 × trọng số môn)
   ```

   Ba trọng số phải nằm trong khoảng 0–100% và cộng đúng 100%. Mặc định theo loại: học tập 60/25/15, vượt khó 50/20/30, doanh nghiệp 50/25/25.
4. Xếp hồ sơ đủ điều kiện theo điểm xét giảm dần; nếu bằng điểm thì dùng GPA, ĐRL, điểm môn thấp nhất và mã sinh viên để phân định ổn định.
5. Đề xuất/dự bị theo số suất còn lại. Hội đồng đăng nhập bằng tài khoản có quyền riêng để phê duyệt hoặc từ chối; người lập đề xuất không tự duyệt hồ sơ đó.
6. Ghi điểm tổng, điểm từng thành phần, thứ hạng và lý do không đạt vào JSON. Có thể xuất CSV chỉ gồm hồ sơ đã được phê duyệt.

**Giới hạn có chủ ý:** trường minh chứng hiện lưu tên tài liệu hoặc mã tham chiếu, không sao chép tài liệu riêng tư vào thư mục dữ liệu. Hệ thống chỉ kiểm tra có khai báo tham chiếu; cán bộ/hội đồng phải xác minh nội dung thực tế.

## 3. Thiết kế lớp

```text
HocBong
├── HocBongHocTap
├── HocBongVuotKho
└── HocBongDoanhNghiep

HoSoHocBong
├── điểm xét tổng
├── điểm thành phần
└── minh chứng tham chiếu

XetDuyetHocBong
├── kiểm tra điều kiện
├── gọi tinh_diem_xet() theo loại học bổng
├── xếp hạng / đề xuất / dự bị
└── phê duyệt / từ chối

DuyetHocBongFrame
├── hàng đợi đề xuất / dự bị
├── bộ lọc và thống kê suất / kinh phí
├── chi tiết điểm / minh chứng
└── quyết định theo quyền Hội đồng
```

Các lớp học bổng kế thừa cùng bộ tiêu chí và ghi đè `tinh_diem_xet()`; lớp cụ thể được chọn từ loại học bổng khi đọc JSON. Trọng số được lưu theo từng học bổng để điều chỉnh theo thể lệ thực tế thay vì khóa cứng theo tên loại.

## 4. Thay đổi dữ liệu và tương thích

- Học bổng bổ sung `trong_so_gpa`, `trong_so_ren_luyen`, `trong_so_mon` và `can_minh_chung`.
- Hồ sơ bổ sung `minh_chung`, `diem_xet` và `chi_tiet_diem`.
- JSON cũ thiếu các trường mới vẫn đọc được; giá trị mặc định được dựng trong model, không cần xóa hay chuyển đổi file dữ liệu hiện có.
- CSV kết quả gồm mã hồ sơ/sinh viên, họ tên, học bổng, điểm tổng, điểm thành phần, số tiền và tham chiếu minh chứng.

## 5. Bảng kiểm thử

Chạy bằng `python -m unittest tests.test_xet_duyet -v` từ thư mục dự án.

| # | Đầu vào / tình huống | Kết quả mong đợi | Kết quả thực tế | Trạng thái |
|---|---|---|---|---|
| 1 | Hai hồ sơ có GPA và các điểm thành phần khác nhau; trọng số 60/25/15 | Xếp theo tổng trọng số, không chỉ theo GPA | Hồ sơ 89.50 điểm đứng trước hồ sơ 82.50 | Đạt |
| 2 | Hồ sơ có điểm môn thấp nhất dưới ngưỡng | Không đạt, lưu lý do và điểm xét | Hồ sơ được đánh dấu Không đạt | Đạt |
| 3 | Điểm nằm đúng tại các ngưỡng GPA, ĐRL và môn | Được xem là đủ điều kiện | Danh sách lý do không đạt rỗng | Đạt |
| 4 | Học bổng vượt khó yêu cầu minh chứng, hồ sơ không có tham chiếu | Từ chối tiếp nhận hồ sơ | Service báo thiếu minh chứng | Đạt |
| 5 | Đọc học bổng JSON cũ, không có trọng số/minh chứng | Tự gán mặc định, giữ tương thích | Dựng đúng lớp vượt khó và nhận diện yêu cầu minh chứng | Đạt |
| 6 | Xếp hạng khi học bổng vẫn trong hạn | Không cho xếp hạng | Nhận lỗi “Chỉ xếp hạng sau khi đã hết hạn” | Đạt |
| 7 | Trọng số 60/25/10 | Không lưu học bổng | Bị từ chối vì tổng không bằng 100% | Đạt |
| 8 | Cán bộ CTSV tự gọi thao tác phê duyệt | Không có quyền phê duyệt | Phát sinh lỗi phân quyền | Đạt |
| 9 | Xuất CSV khi chưa có hồ sơ được duyệt | Không tạo danh sách trúng tuyển rỗng | Báo chưa có hồ sơ được phê duyệt | Đạt |
| 10 | Xuất hồ sơ đã được hội đồng duyệt | CSV có tiêu đề và điểm xét /100 | Ghi thành công 1 hồ sơ, điểm 89.50 | Đạt |
| 11 | Hội đồng từ chối hồ sơ Đề xuất khi có hồ sơ Dự bị | Dự bị cao nhất được chuyển lên Đề xuất | Đã từ chối hồ sơ đầu và đôn hồ sơ kế tiếp | Đạt |
| 12 | Làm mới trang sau khi JSON được cập nhật | Nạp lại trạng thái hồ sơ mới nhất từ file | Đọc đúng ghi chú đã cập nhật | Đạt |

Kết quả chạy tự động trong môi trường phát triển: 12/12 kiểm thử nghiệp vụ xét duyệt đạt; `compileall` không báo lỗi cú pháp. Kiểm thử hiển thị trực tiếp trên Windows/macOS/Linux cần chạy trên máy có giao diện Tkinter.

## 6. Hướng dẫn sử dụng nhanh

1. Mở **Học bổng**, chọn hoặc thêm loại học bổng.
2. Nhập ba trọng số; kiểm tra tổng bằng 100%. Bật **Bắt buộc cung cấp minh chứng** nếu tiêu chí yêu cầu.
3. Trong **Hồ sơ & xét duyệt**, tiếp nhận hồ sơ và nhập điểm môn thấp nhất cùng tên/mã minh chứng khi cần.
4. Sau khi hết hạn, chọn học bổng rồi bấm **Lọc & xếp hạng**. Kiểm tra cột **Điểm xét/100**, điểm thành phần và lý do không đạt.
5. Mở **Xét duyệt học bổng**, lọc học bổng/trạng thái, chọn hồ sơ để xem toàn bộ điểm và tham chiếu minh chứng. Tài khoản Hội đồng duyệt có thể phê duyệt hồ sơ Đề xuất hoặc từ chối Đề xuất/Dự bị với lý do bắt buộc.
6. Khi từ chối hồ sơ Đề xuất, kiểm tra hàng đợi vì ứng dụng tự chuyển hồ sơ Dự bị đứng đầu lên Đề xuất. Cán bộ, quản trị viên và hội đồng có thể xuất CSV các hồ sơ đã được duyệt.

## 7. Hạng mục còn ngoài phạm vi

Đề cương môn học yêu cầu có một chức năng crawl hoặc dùng API rồi lưu JSON. Mã nguồn hiện tại không chỉ ra nguồn API/crawl hợp lệ của trường; bản cập nhật này không thêm một nguồn dữ liệu không liên quan đến hồ sơ học bổng. Cần thống nhất nguồn dữ liệu được phép dùng trước khi triển khai hạng mục đó.
