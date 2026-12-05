from datetime import datetime, date
import re
import unicodedata

DINH_DANG_NGAY = "%d/%m/%Y"


class HocBong:
    """Một loại học bổng: thông tin giới thiệu + điều kiện xét + thời gian xét."""

    TRONG_SO_MAC_DINH = (60.0, 25.0, 15.0)
    CAN_MINH_CHUNG_MAC_DINH = False

    def __init__(self, ma_hoc_bong, ten_hoc_bong, gia_tri,
                 gpa_toi_thieu, diem_ren_luyen_toi_thieu,
                 so_suat=1, loai="", doi_tuong="", yeu_cau="",
                 diem_mon_toi_thieu=5.0,
                 ngay_bat_dau="", ngay_ket_thuc="",
                 can_cu="", xet_tu_dong=True,
                 trong_so_gpa=None, trong_so_ren_luyen=None,
                 trong_so_mon=None, can_minh_chung=None):

        self.ma_hoc_bong = ma_hoc_bong
        self.ten_hoc_bong = ten_hoc_bong
        self.gia_tri = self._doc_so_tien(gia_tri)   # giá trị MỖI SUẤT (VNĐ)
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

        mac_dinh = self.TRONG_SO_MAC_DINH
        self.trong_so_gpa = float(mac_dinh[0] if trong_so_gpa is None else trong_so_gpa)
        self.trong_so_ren_luyen = float(
            mac_dinh[1] if trong_so_ren_luyen is None else trong_so_ren_luyen
        )
        self.trong_so_mon = float(mac_dinh[2] if trong_so_mon is None else trong_so_mon)

        if can_minh_chung is None:
            self.can_minh_chung = (
                self.CAN_MINH_CHUNG_MAC_DINH or self._yeu_cau_minh_chung()
            )
        else:
            self.can_minh_chung = bool(can_minh_chung)

    @staticmethod
    def _doc_so_tien(gia_tri):
        """Đọc số tiền từ số hoặc chuỗi: '1.500.000', '1,500,000.00', '1500000 VNĐ'..."""
        if isinstance(gia_tri, (int, float)) and not isinstance(gia_tri, bool):
            return float(gia_tri)
        chuoi = str(gia_tri or "").strip()
        # Bỏ phần thập phân toàn số 0 ở cuối (".00", ",0") trước khi bỏ dấu phân cách
        chuoi = re.sub(r"[.,]0{1,2}(?=\D*$)", "", chuoi)
        so = re.sub(r"\D", "", chuoi)               # chỉ giữ chữ số
        return float(so) if so else 0.0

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
        if isinstance(ngay, datetime):              # tránh lỗi so sánh datetime với date
            ngay = ngay.date()

        try:
            bat_dau = self.doc_ngay(self.ngay_bat_dau)
            ket_thuc = self.doc_ngay(self.ngay_ket_thuc)
        except (ValueError, AttributeError):
            return "Chưa đặt thời gian"

        if ket_thuc < bat_dau:                      # ngày kết thúc trước ngày bắt đầu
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
    def kiem_tra_dieu_kien(self, gpa, diem_ren_luyen, diem_mon_thap_nhat=10.0,
                           minh_chung=""):
        """Trả về danh sách lý do KHÔNG đạt. Danh sách rỗng = đủ điều kiện."""
        ly_do = []

        if gpa < self.gpa_toi_thieu:
            ly_do.append(f"GPA {gpa:g} < {self.gpa_toi_thieu:g}")

        if diem_ren_luyen < self.diem_ren_luyen_toi_thieu:
            ly_do.append(
                f"ĐRL {diem_ren_luyen:g} < {self.diem_ren_luyen_toi_thieu:g}"
            )

        if diem_mon_thap_nhat < self.diem_mon_toi_thieu:
            ly_do.append(
                f"có môn {diem_mon_thap_nhat:g} điểm "
                f"(< {self.diem_mon_toi_thieu:g})"
            )

        if self.can_minh_chung and not str(minh_chung or "").strip():
            ly_do.append("chưa cung cấp minh chứng bắt buộc")

        return ly_do

    @staticmethod
    def _bo_dau(chuoi):
        chuoi = str(chuoi).replace("đ", "d").replace("Đ", "D")
        return "".join(
            ky_tu for ky_tu in unicodedata.normalize("NFD", chuoi.lower())
            if unicodedata.category(ky_tu) != "Mn"
        )

    def _yeu_cau_minh_chung(self):
        van_ban = self._bo_dau(f"{self.loai} {self.doi_tuong} {self.yeu_cau}")
        return any(tu_khoa in van_ban for tu_khoa in ("minh chung", "xac nhan", "chung tu"))

    # ---------- Tính điểm ----------
    def tinh_diem_xet(self, gpa, diem_ren_luyen, diem_mon_thap_nhat):
        """Tính điểm xét /100 và trả cả điểm thành phần để giải thích kết quả.

        Các lớp con chỉ cần đổi TRONG_SO_MAC_DINH; chỉ override khi cần công thức khác.
        """
        thanh_phan = {
            "GPA": float(gpa) / 4.0 * self.trong_so_gpa,
            "Điểm rèn luyện": float(diem_ren_luyen) / 100.0 * self.trong_so_ren_luyen,
            "Môn thấp nhất": float(diem_mon_thap_nhat) / 10.0 * self.trong_so_mon,
        }
        return round(sum(thanh_phan.values()), 2), {
            ten: round(diem, 2) for ten, diem in thanh_phan.items()
        }

    def thong_tin_trong_so(self):
        return (
            f"GPA {self.trong_so_gpa:g}% · "
            f"ĐRL {self.trong_so_ren_luyen:g}% · "
            f"Môn thấp nhất {self.trong_so_mon:g}%"
        )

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
            f"• Công thức điểm: {self.thong_tin_trong_so()}\n"
            f"• Minh chứng bắt buộc: {'Có' if self.can_minh_chung else 'Không'}\n"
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
            "xet_tu_dong": self.xet_tu_dong,
            "trong_so_gpa": self.trong_so_gpa,
            "trong_so_ren_luyen": self.trong_so_ren_luyen,
            "trong_so_mon": self.trong_so_mon,
            "can_minh_chung": self.can_minh_chung,
        }

    # Chuyển dictionary thành đối tượng (file cũ thiếu trường vẫn đọc được)
    @staticmethod
    def from_dict(data):
        return tao_hoc_bong(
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
            xet_tu_dong=data.get("xet_tu_dong", True),
            trong_so_gpa=data.get("trong_so_gpa"),
            trong_so_ren_luyen=data.get("trong_so_ren_luyen"),
            trong_so_mon=data.get("trong_so_mon"),
            can_minh_chung=data.get("can_minh_chung"),
        )


class HocBongHocTap(HocBong):
    """Học bổng thành tích: GPA được ưu tiên cao nhất."""

    TRONG_SO_MAC_DINH = (60.0, 25.0, 15.0)


class HocBongVuotKho(HocBong):
    """Học bổng vượt khó: yêu cầu minh chứng và dùng hồ sơ đủ điều kiện để xếp hạng."""

    TRONG_SO_MAC_DINH = (50.0, 20.0, 30.0)
    CAN_MINH_CHUNG_MAC_DINH = True


class HocBongDoanhNghiep(HocBong):
    """Học bổng doanh nghiệp: tiêu chí có thể điều chỉnh theo thể lệ tài trợ."""

    TRONG_SO_MAC_DINH = (50.0, 25.0, 25.0)


def tao_hoc_bong(ma_hoc_bong, ten_hoc_bong, gia_tri,
                 gpa_toi_thieu, diem_ren_luyen_toi_thieu, **kwargs):
    """Chọn lớp học bổng theo loại để dùng đúng hồ sơ mặc định và phương thức tính điểm."""
    van_ban = HocBong._bo_dau(
        f"{kwargs.get('loai', '')} {ten_hoc_bong}"
    )
    if "vuot kho" in van_ban or "kho khan" in van_ban:
        lop = HocBongVuotKho
    elif "doanh nghiep" in van_ban or "tai tro" in van_ban:
        lop = HocBongDoanhNghiep
    elif "khuyen khich" in van_ban or "hoc tap" in van_ban or "xuat sac" in van_ban:
        lop = HocBongHocTap
    else:
        lop = HocBong
    return lop(
        ma_hoc_bong, ten_hoc_bong, gia_tri, gpa_toi_thieu, diem_ren_luyen_toi_thieu,
        **kwargs
    )