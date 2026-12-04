from datetime import datetime, date

DINH_DANG_NGAY = "%d/%m/%Y"


class HocBong:
    """Một loại học bổng: thông tin giới thiệu + điều kiện xét + thời gian xét."""

    def __init__(self, ma_hoc_bong, ten_hoc_bong, gia_tri,
                 gpa_toi_thieu, diem_ren_luyen_toi_thieu,
                 so_suat=1, loai="", doi_tuong="", yeu_cau="",
                 diem_mon_toi_thieu=5.0,
                 ngay_bat_dau="", ngay_ket_thuc="",
                 can_cu="", xet_tu_dong=True):

        self.ma_hoc_bong = ma_hoc_bong
        self.ten_hoc_bong = ten_hoc_bong
        self.gia_tri = gia_tri                      # giá trị MỖI SUẤT (VNĐ)
        self.gpa_toi_thieu = gpa_toi_thieu
        self.diem_ren_luyen_toi_thieu = diem_ren_luyen_toi_thieu

        self.so_suat = so_suat                      # số suất của học bổng
        self.loai = loai                            # loại học bổng
        self.doi_tuong = doi_tuong                  # đối tượng được xét
        self.yeu_cau = yeu_cau                      # yêu cầu (mô tả ngắn)
        self.diem_mon_toi_thieu = diem_mon_toi_thieu  # không môn nào dưới mức này
        self.ngay_bat_dau = ngay_bat_dau            # dd/mm/yyyy
        self.ngay_ket_thuc = ngay_ket_thuc          # dd/mm/yyyy
        self.can_cu = can_cu                        # điều kiện lấy từ đâu
        self.xet_tu_dong = xet_tu_dong              # True: lọc/xét hàng loạt

    # ---------- Tổng giá trị ----------
    @property
    def tong_gia_tri(self):
        return self.gia_tri * self.so_suat

    # ---------- Thời gian xét ----------
    @staticmethod
    def doc_ngay(chuoi):
        """Chuyển 'dd/mm/yyyy' thành date. Sai định dạng -> ValueError."""
        return datetime.strptime(chuoi.strip(), DINH_DANG_NGAY).date()

    def trang_thai_xet(self, ngay=None):
        """Trả về: 'Chưa mở' / 'Đang mở' / 'Đã đóng' / 'Chưa đặt thời gian'."""
        ngay = ngay or date.today()

        try:
            bat_dau = self.doc_ngay(self.ngay_bat_dau)
            ket_thuc = self.doc_ngay(self.ngay_ket_thuc)
        except (ValueError, AttributeError):
            return "Chưa đặt thời gian"

        if ngay < bat_dau:
            return "Chưa mở"
        if ngay > ket_thuc:
            return "Đã đóng"
        return "Đang mở"

    def dang_mo(self, ngay=None):
        return self.trang_thai_xet(ngay) == "Đang mở"

    def thoi_gian_xet(self):
        if self.ngay_bat_dau and self.ngay_ket_thuc:
            return f"{self.ngay_bat_dau} - {self.ngay_ket_thuc}"
        return "Chưa đặt"

    # ---------- Kiểm tra điều kiện (một nơi duy nhất) ----------
    def kiem_tra_dieu_kien(self, gpa, diem_ren_luyen, diem_mon_thap_nhat=10.0):
        """Trả về danh sách lý do KHÔNG đạt. Danh sách rỗng = đủ điều kiện."""
        ly_do = []

        if gpa < self.gpa_toi_thieu:
            ly_do.append(
                f"GPA {gpa} < {self.gpa_toi_thieu}"
            )

        if diem_ren_luyen < self.diem_ren_luyen_toi_thieu:
            ly_do.append(
                f"ĐRL {diem_ren_luyen:g} < {self.diem_ren_luyen_toi_thieu:g}"
            )

        if diem_mon_thap_nhat < self.diem_mon_toi_thieu:
            ly_do.append(
                f"có môn {diem_mon_thap_nhat:g} điểm "
                f"(< {self.diem_mon_toi_thieu:g})"
            )

        return ly_do

    # ---------- Mô tả chi tiết (dùng cho màn hình giới thiệu) ----------
    def mo_ta_chi_tiet(self):
        hinh_thuc = (
            "Lọc và xét duyệt tự động hàng loạt theo điểm"
            if self.xet_tu_dong
            else "Đăng ký thủ công kèm minh chứng (số lượng ít)"
        )

        return (
            f"{self.ten_hoc_bong}  ({self.ma_hoc_bong})\n"
            f"• Loại học bổng: {self.loai or '—'}\n"
            f"• Đối tượng: {self.doi_tuong or '—'}\n"
            f"• Yêu cầu: {self.yeu_cau or '—'}\n"
            f"• Điều kiện chi tiết: GPA ≥ {self.gpa_toi_thieu:g}/4.0; "
            f"điểm rèn luyện ≥ {self.diem_ren_luyen_toi_thieu:g}; "
            f"không có môn nào dưới {self.diem_mon_toi_thieu:g} điểm\n"
            f"• Giá trị mỗi suất: {self.gia_tri:,.0f} VNĐ   |   "
            f"Số suất: {self.so_suat}   |   "
            f"Tổng giá trị: {self.tong_gia_tri:,.0f} VNĐ\n"
            f"• Thời gian xét: {self.thoi_gian_xet()}  "
            f"({self.trang_thai_xet()})\n"
            f"• Hình thức xét: {hinh_thuc}\n"
            f"• Căn cứ / nguồn điều kiện: {self.can_cu or '—'}"
        )

    # Hiển thị thông tin học bổng
    def hien_thi(self):
        print(self.mo_ta_chi_tiet())

    # Chuyển đối tượng thành dictionary
    def to_dict(self):
        return {
            "ma_hoc_bong": self.ma_hoc_bong,
            "ten_hoc_bong": self.ten_hoc_bong,
            "loai": self.loai,
            "doi_tuong": self.doi_tuong,
            "yeu_cau": self.yeu_cau,
            "gia_tri": self.gia_tri,
            "so_suat": self.so_suat,
            "gpa_toi_thieu": self.gpa_toi_thieu,
            "diem_ren_luyen_toi_thieu": self.diem_ren_luyen_toi_thieu,
            "diem_mon_toi_thieu": self.diem_mon_toi_thieu,
            "ngay_bat_dau": self.ngay_bat_dau,
            "ngay_ket_thuc": self.ngay_ket_thuc,
            "can_cu": self.can_cu,
            "xet_tu_dong": self.xet_tu_dong
        }

    # Chuyển dictionary thành đối tượng (file cũ thiếu trường vẫn đọc được)
    @staticmethod
    def from_dict(data):
        return HocBong(
            data["ma_hoc_bong"],
            data["ten_hoc_bong"],
            data["gia_tri"],
            data["gpa_toi_thieu"],
            data["diem_ren_luyen_toi_thieu"],
            so_suat=data.get("so_suat", 1),
            loai=data.get("loai", ""),
            doi_tuong=data.get("doi_tuong", ""),
            yeu_cau=data.get("yeu_cau", ""),
            diem_mon_toi_thieu=data.get("diem_mon_toi_thieu", 5.0),
            ngay_bat_dau=data.get("ngay_bat_dau", ""),
            ngay_ket_thuc=data.get("ngay_ket_thuc", ""),
            can_cu=data.get("can_cu", ""),
            xet_tu_dong=data.get("xet_tu_dong", True)
        )
