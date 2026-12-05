
"""Hồ sơ đăng ký học bổng và các trạng thái xét duyệt."""

import math


class HoSoHocBong:
    CHO_XET = "Chờ xét"
    KHONG_DAT = "Không đạt"
    DE_XUAT = "Đề xuất"
    DU_BI = "Dự bị"
    DA_DUYET = "Đã duyệt"
    TU_CHOI = "Từ chối"

    CAC_TRANG_THAI = (
        CHO_XET, KHONG_DAT, DE_XUAT, DU_BI, DA_DUYET, TU_CHOI
    )

    TRUONG = (
        "ma_ho_so", "ma_sv", "ma_hb", "gpa", "diem_ren_luyen",
        "diem_mon_thap_nhat", "gia_tri", "ly_do", "trang_thai",
        "ghi_chu", "nguoi_de_xuat", "nguoi_duyet", "minh_chung",
        "diem_xet", "chi_tiet_diem", "tep_minh_chung",
        "nguoi_duyet_ho_ten", "nguoi_duyet_vai_tro"
    )

    def __init__(
        self, ma_ho_so, ma_sv, ma_hb, gpa, diem_ren_luyen,
        diem_mon_thap_nhat, gia_tri, ly_do="", trang_thai=CHO_XET,
        ghi_chu="", nguoi_de_xuat="", nguoi_duyet="", minh_chung="",
        diem_xet=None, chi_tiet_diem=None, tep_minh_chung=None,
        nguoi_duyet_ho_ten="", nguoi_duyet_vai_tro=""
    ):

        self.ma_ho_so = str(ma_ho_so).strip()
        self.ma_sv = str(ma_sv).strip()
        self.ma_hb = str(ma_hb).strip()

        # Điểm được chụp lại tại thời điểm nộp hồ sơ
        try:
            self.gpa = float(gpa)
            self.diem_ren_luyen = float(diem_ren_luyen)
            self.diem_mon_thap_nhat = float(diem_mon_thap_nhat)
        except (ValueError, TypeError):
            raise ValueError("Các điểm phải là số hợp lệ.") from None

        self.gia_tri = gia_tri
        self.ly_do = ly_do
        self.trang_thai = trang_thai
        self.ghi_chu = ghi_chu
        self.nguoi_de_xuat = nguoi_de_xuat
        self.nguoi_duyet = nguoi_duyet

        self.nguoi_duyet_ho_ten = str(
            nguoi_duyet_ho_ten or ""
        ).strip()

        self.nguoi_duyet_vai_tro = str(
            nguoi_duyet_vai_tro or ""
        ).strip()

        self.minh_chung = str(minh_chung or "").strip()

        try:
            self.diem_xet = (
                None if diem_xet in (None, "") else float(diem_xet)
            )
        except (ValueError, TypeError):
            raise ValueError("Điểm xét phải là số hợp lệ.") from None

        self.chi_tiet_diem = dict(chi_tiet_diem or {})

        # Đường dẫn tương đối so với thư mục data
        self.tep_minh_chung = [
            str(t) for t in (tep_minh_chung or []) if str(t).strip()
        ]

        # Kiểm tra mã hồ sơ
        if not self.ma_ho_so:
            raise ValueError("Mã hồ sơ không được để trống.")

        if not self.ma_sv:
            raise ValueError("Mã sinh viên không được để trống.")

        if not self.ma_hb:
            raise ValueError("Mã học bổng không được để trống.")

        # Kiểm tra điểm
        cac_diem = {
            "GPA": (self.gpa, 0, 4),
            "Điểm rèn luyện": (self.diem_ren_luyen, 0, 100),
            "Điểm môn thấp nhất": (self.diem_mon_thap_nhat, 0, 10),
        }

        for ten, (diem, min_diem, max_diem) in cac_diem.items():
            if not math.isfinite(diem):
                raise ValueError(f"{ten} phải là số hữu hạn.")

            if not min_diem <= diem <= max_diem:
                raise ValueError(
                    f"{ten} phải nằm trong khoảng {min_diem} đến {max_diem}."
                )

        # Kiểm tra giá trị học bổng
        try:
            self.gia_tri = float(self.gia_tri)
        except (ValueError, TypeError):
            raise ValueError(
                "Giá trị học bổng phải là số hợp lệ."
            ) from None

        if not math.isfinite(self.gia_tri) or self.gia_tri <= 0:
            raise ValueError("Giá trị học bổng phải lớn hơn 0.")

        # Kiểm tra điểm xét
        if self.diem_xet is not None:
            if not math.isfinite(self.diem_xet):
                raise ValueError("Điểm xét phải là số hữu hạn.")

            if not 0 <= self.diem_xet <= 100:
                raise ValueError("Điểm xét phải từ 0 đến 100.")

        # Kiểm tra trạng thái hồ sơ
        if self.trang_thai not in self.CAC_TRANG_THAI:
            raise ValueError(
                f"Trạng thái không hợp lệ: {self.trang_thai}"
            )

    @property
    def noi_dung_minh_chung(self):
        """Chuỗi minh chứng dùng để kiểm tra điều kiện."""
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
                "nguoi_duyet_ho_ten": data.get(
                    "nguoi_duyet_ho_ten", ""
                ),
                "nguoi_duyet_vai_tro": data.get(
                    "nguoi_duyet_vai_tro", ""
                ),
            })

            return cls(**du_lieu)

        except (KeyError, TypeError) as e:
            raise ValueError(f"Hồ sơ sai định dạng: {e}") from None

    def __str__(self):
        dong = (
            f"{self.ma_ho_so} | SV {self.ma_sv} | HB {self.ma_hb} | "
            f"GPA {self.gpa:.2f} | ĐRL {self.diem_ren_luyen:g} | "
            f"Môn thấp nhất {self.diem_mon_thap_nhat:g} | {self.trang_thai}"
        )

        return f"{dong} ({self.ghi_chu})" if self.ghi_chu else dong
