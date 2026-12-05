from services.luu_tru_json import LoiFileError
from services.quan_ly_sinh_vien import QuanLySinhVien
from services.rang_buoc_ho_so import sinh_vien_co_ho_so
from models.hoc_bong import HocBong
from models.sinh_vien import DuLieuKhongHopLeError
from services.quan_ly_hoc_bong import QuanLyHocBong
from services.thong_ke_ho_so import ThongKe
from services.xet_duyet import XetDuyetHocBong

def in_sinh_vien(ds):
    if not ds:
        print("Không có sinh viên nào.")
        return
    print(f"{'Mã SV':<14}{'Họ tên':<28}{'Lớp':<14}{'GPA':>5}{'ĐRL':>7}")
    for sv in ds:
        print(f"{sv.ma_sv:<14}{sv.ho_ten:<28}{sv.lop:<14}{sv.gpa:>5.2f}{sv.diem_ren_luyen:>7.1f}")


def them_sinh_vien(ql_sv):
    sv = ql_sv.them(
        input("Mã SV: ").strip(),
        input("Họ tên: ").strip(),
        input("Lớp: ").strip(),
        float(input("GPA: ").strip()),
        float(input("Điểm rèn luyện: ").strip()),
    )
    print("Đã thêm sinh viên", sv.ma_sv)


def sua_sinh_vien(ql_sv):
    sv = ql_sv.lay_theo_ma(input("Mã SV cần sửa: "))
    if sv is None:
        print("Không tìm thấy sinh viên.")
        return
    print("Nhấn Enter để giữ giá trị cũ.")
    ho_ten = input(f"Họ tên [{sv.ho_ten}]: ").strip()
    lop = input(f"Lớp [{sv.lop}]: ").strip()
    gpa = input(f"GPA [{sv.gpa}]: ").strip()
    drl = input(f"Điểm rèn luyện [{sv.diem_ren_luyen}]: ").strip()
    ql_sv.sua(
        sv.ma_sv,
        ho_ten or sv.ho_ten,
        lop or sv.lop,
        float(gpa) if gpa else sv.gpa,
        float(drl) if drl else sv.diem_ren_luyen,
    )
    print("Đã sửa.")


def xoa_sinh_vien(ql_sv):
    ma = input("Mã SV cần xóa: ").strip()
    ql_sv.xoa(ma, kiem_tra_rang_buoc=sinh_vien_co_ho_so)
    print("Đã xóa.")


def nhap_hoc_bong(ma, cu=None):
    """Nhập thông tin học bổng. Khi sửa (cu khác None), Enter để giữ giá trị cũ."""
    du_lieu = cu.to_dict() if cu else {"ma_hoc_bong": ma}
    cac_truong = (
        ("ten_hoc_bong", "Tên học bổng", str, ""),
        ("gia_tri", "Giá trị mỗi suất (VNĐ)", int, ""),
        ("so_suat", "Số suất", int, 1),
        ("gpa_toi_thieu", "GPA tối thiểu", float, ""),
        ("diem_ren_luyen_toi_thieu", "ĐRL tối thiểu", float, ""),
        ("diem_mon_toi_thieu", "Điểm môn tối thiểu", float, 5.0),
        ("ngay_bat_dau", "Ngày mở (dd/mm/yyyy)", str, ""),
        ("ngay_ket_thuc", "Ngày đóng (dd/mm/yyyy)", str, ""),
    )
    for khoa, nhan, kieu, mac_dinh in cac_truong:
        hien_tai = du_lieu.get(khoa, mac_dinh)
        nhap = input(f"{nhan} [{hien_tai}]: ").strip()
        du_lieu[khoa] = kieu(nhap if nhap else hien_tai)
    return HocBong.from_dict(du_lieu)


def menu():
    print("\n===== HỆ THỐNG QUẢN LÝ HỌC BỔNG =====")
    print(" 1. Thêm sinh viên        2. Danh sách sinh viên")
    print(" 3. Tìm sinh viên         4. Sửa sinh viên")
    print(" 5. Xóa sinh viên         6. Sắp xếp sinh viên")
    print(" 7. Danh sách học bổng    8. Thêm học bổng")
    print(" 9. Sửa học bổng         10. Xóa học bổng")
    print("11. Nộp hồ sơ            12. Xếp hạng, đề xuất")
    print("13. Phê duyệt            14. Từ chối")
    print("15. Danh sách hồ sơ      16. Thống kê")
    print(" 0. Thoát")


def main_console():
    try:
        ql_sv = QuanLySinhVien()
        ql_hb = QuanLyHocBong()

        xet = XetDuyetHocBong(ql_sv, ql_hb)
    except (LoiFileError, ValueError, KeyError) as e:
        print("Không đọc được dữ liệu:", e)
        return
    for loi in ql_sv.loi_khi_tai:
        print("Cảnh báo:", loi)

    while True:
        menu()
        chon = input("Chọn chức năng: ").strip()
        try:
            if chon == "1":
                them_sinh_vien(ql_sv)
            elif chon == "2":
                in_sinh_vien(ql_sv.danh_sach())
            elif chon == "3":
                in_sinh_vien(ql_sv.tim_kiem(input("Nhập mã/tên/lớp cần tìm: ")))
            elif chon == "4":
                sua_sinh_vien(ql_sv)
            elif chon == "5":
                xoa_sinh_vien(ql_sv)
            elif chon == "6":
                truong = input("Sắp theo (ma_sv/ho_ten/lop/gpa/diem_ren_luyen): ").strip()
                giam = input("Giảm dần? (c/k): ").strip().lower() == "c"
                in_sinh_vien(ql_sv.sap_xep(truong, giam))
            elif chon == "7":
                ql_hb.hien_thi_danh_sach()
            elif chon == "8":
                ql_hb.them_hoc_bong(nhap_hoc_bong(input("Mã học bổng: ").strip()))
                print("Đã thêm học bổng.")
            elif chon == "9":
                cu = ql_hb.tim_hoc_bong(input("Mã học bổng cần sửa: "))
                if cu is None:
                    raise ValueError("Không tìm thấy học bổng.")
                ql_hb.sua_hoc_bong(nhap_hoc_bong(cu.ma_hoc_bong, cu))
                print("Đã sửa học bổng.")
            elif chon == "10":
                ql_hb.xoa_hoc_bong(input("Mã học bổng cần xóa: "), xet.co_ho_so_hoc_bong)
                print("Đã xóa học bổng.")
            elif chon == "11":
                hs = xet.nop_ho_so(
                    input("Mã SV: "), input("Mã học bổng: "),
                    float(input("Điểm môn thấp nhất (0-10): ")),
                    input("Người nhập hồ sơ: "), input("Lý do đăng ký: "))
                print("Đã tạo hồ sơ", hs.ma_ho_so)
            elif chon == "12":
                ds = xet.xep_hang(input("Mã học bổng: ").strip(), input("Người đề xuất: "))
                for hs in ds:
                    print(hs)
                print(f"Có {len(ds)} hồ sơ đủ điều kiện.")
            elif chon == "13":
                xet.phe_duyet(input("Mã hồ sơ: "), input("Người duyệt: "))
                print("Đã phê duyệt.")
            elif chon == "14":
                xet.tu_choi(input("Mã hồ sơ: "), input("Người duyệt: "), input("Lý do từ chối: "))
                print("Đã từ chối.")
            elif chon == "15":
                for hs in xet.danh_sach_ho_so:
                    print(hs)
                if not xet.danh_sach_ho_so:
                    print("Chưa có hồ sơ.")
            elif chon == "16":
                ThongKe.hien_thi(xet.danh_sach_ho_so)
            elif chon == "0":
                print("Tạm biệt!")
                break
            else:
                print("Lựa chọn không hợp lệ.")
        except (DuLieuKhongHopLeError, LoiFileError, ValueError) as e:
            print("Lỗi:", e)


def main():
    """Điểm khởi chạy mặc định: mở ứng dụng giao diện có đăng nhập và phân quyền."""
    from ui.cua_so_chinh import main as main_giao_dien

    main_giao_dien()


if __name__ == "__main__":
    main()
