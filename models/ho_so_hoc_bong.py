"""Hồ sơ đăng ký học bổng và các trạng thái xét duyệt."""


class HoSoHocBong:
    CHO_XET = "Chờ xét"
    KHONG_DAT = "Không đạt"
    DE_XUAT = "Đề xuất"
    DU_BI = "Dự bị"
    DA_DUYET = "Đã duyệt"
    TU_CHOI = "Từ chối"
    CAC_TRANG_THAI = (CHO_XET, KHONG_DAT, DE_XUAT, DU_BI, DA_DUYET, TU_CHOI)

    TRUONG = ("ma_ho_so", "ma_sv", "ma_hb", "gpa", "diem_ren_luyen",
              "diem_mon_thap_nhat", "gia_tri", "ly_do", "trang_thai",
              "ghi_chu", "nguoi_de_xuat", "nguoi_duyet", "minh_chung",
              "diem_xet", "chi_tiet_diem", "tep_minh_chung")

    def __init__(self, ma_ho_so, ma_sv, ma_hb, gpa, diem_ren_luyen,
                 diem_mon_thap_nhat, gia_tri, ly_do="", trang_thai=CHO_XET,
                 ghi_chu="", nguoi_de_xuat="", nguoi_duyet="", minh_chung="",
                 diem_xet=None, chi_tiet_diem=None, tep_minh_chung=None):
        self.ma_ho_so = str(ma_ho_so).strip()
        self.ma_sv = str(ma_sv).strip()
        self.ma_hb = str(ma_hb).strip()
        # Điểm được chụp lại tại thời điểm nộp hồ sơ
        self.gpa = float(gpa)
        self.diem_ren_luyen = float(diem_ren_luyen)
        self.diem_mon_thap_nhat = float(diem_mon_thap_nhat)
        self.gia_tri = gia_tri
        self.ly_do = ly_do
        self.trang_thai = trang_thai
        self.ghi_chu = ghi_chu
        self.nguoi_de_xuat = nguoi_de_xuat
        self.nguoi_duyet = nguoi_duyet
        self.minh_chung = str(minh_chung or "").strip()
        self.diem_xet = None if diem_xet in (None, "") else float(diem_xet)
        self.chi_tiet_diem = dict(chi_tiet_diem or {})
        # Đường dẫn tương đối (so với thư mục data) của các tệp/hình minh chứng đã đính kèm
        self.tep_minh_chung = [str(t) for t in (tep_minh_chung or []) if str(t).strip()]

        if not self.ma_ho_so:
            raise ValueError("Mã hồ sơ không được để trống.")
        if not 0 <= self.diem_mon_thap_nhat <= 10:
            raise ValueError("Điểm môn thấp nhất phải từ 0 đến 10.")
        if self.diem_xet is not None and not 0 <= self.diem_xet <= 100:
            raise ValueError("Điểm xét phải từ 0 đến 100.")
        if self.trang_thai not in self.CAC_TRANG_THAI:
            raise ValueError(f"Trạng thái không hợp lệ: {self.trang_thai}")

    @property
    def noi_dung_minh_chung(self):
        """Chuỗi minh chứng dùng để kiểm tra điều kiện: ghi chú gõ tay hoặc có tệp đính kèm."""
        if self.minh_chung:
            return self.minh_chung
        return "(đính kèm tệp)" if self.tep_minh_chung else ""

    def to_dict(self):
        return {t: getattr(self, t) for t in self.TRUONG}

    @classmethod
    def from_dict(cls, data):
        try:
            bat_buoc = cls.TRUONG[:12]
            du_lieu = {t: data[t] for t in bat_buoc}
            du_lieu.update({
                "minh_chung": data.get("minh_chung", ""),
                "diem_xet": data.get("diem_xet"),
                "chi_tiet_diem": data.get("chi_tiet_diem", {}),
                "tep_minh_chung": data.get("tep_minh_chung", []),
            })
            return cls(**du_lieu)
        except (KeyError, TypeError) as e:
            raise ValueError(f"Hồ sơ sai định dạng: {e}") from None

    def __str__(self):
        dong = (f"{self.ma_ho_so} | SV {self.ma_sv} | HB {self.ma_hb} | "
                f"GPA {self.gpa:.2f} | ĐRL {self.diem_ren_luyen:g} | "
                f"Môn thấp nhất {self.diem_mon_thap_nhat:g} | {self.trang_thai}")
        return f"{dong} ({self.ghi_chu})" if self.ghi_chu else dong
