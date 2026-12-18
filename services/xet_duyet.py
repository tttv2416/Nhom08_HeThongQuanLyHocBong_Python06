"""Nghiệp vụ nộp hồ sơ, xếp hạng và phê duyệt học bổng.

Mọi thao tác nhận tai_khoan (đối tượng TaiKhoan đã đăng nhập):
- Quyền được kiểm tra ở tầng services.
- Danh tính người đề xuất và người duyệt lấy từ tài khoản.
"""

import os

from config import DUONG_DAN_HO_SO
from models.ho_so_hoc_bong import HoSoHocBong as HS
from models.tai_khoan import SINH_VIEN
from services.luu_minh_chung import (
    kiem_tra_tep, luu_tep_minh_chung, xoa_tep_minh_chung,
)
from services.luu_tru_json import LuuTruJSON
from services.nhat_ky import NhatKy
from services.phan_quyen import LoiPhanQuyen, yeu_cau_quyen


def _khoa_xep_hang(hs):
    return (
        -(hs.diem_xet if hs.diem_xet is not None else 0),
        -hs.gpa,
        -hs.diem_ren_luyen,
        -hs.diem_mon_thap_nhat,
        hs.ma_sv,
    )


def _chi_tiet_diem(hs):
    return " + ".join(
        f"{ten} {diem:.2f}" for ten, diem in hs.chi_tiet_diem.items()
    )


class XetDuyetHocBong:
    def __init__(self, ql_sv, ql_hb, duong_dan=DUONG_DAN_HO_SO):
        self.ql_sv = ql_sv
        self.ql_hb = ql_hb
        self.__luu_tru = LuuTruJSON(duong_dan)
        self.nhat_ky = NhatKy(
            os.path.join(os.path.dirname(duong_dan), "nhat_ky.log")
        )
        self.danh_sach_ho_so = []
        self.doc_du_lieu()

    def doc_du_lieu(self):
        """Nạp hồ sơ từ JSON."""
        self.danh_sach_ho_so = [
            HS.from_dict(d) for d in self.__luu_tru.doc()
        ]
        return self.danh_sach_ho_so

    # ---------- Tra cứu ----------

    def ho_so_hien_thi(self, tai_khoan):
        """Sinh viên chỉ được xem hồ sơ của chính mình."""
        yeu_cau_quyen(tai_khoan, "xem_ho_so")

        if tai_khoan.vai_tro == SINH_VIEN:
            return [
                h for h in self.danh_sach_ho_so
                if h.ma_sv == tai_khoan.ma_sv
            ]

        return list(self.danh_sach_ho_so)

    def tim_ho_so(self, ma_ho_so):
        ma = str(ma_ho_so).strip().upper()

        if not ma:
            raise ValueError("Mã hồ sơ không được để trống.")

        hs = next(
            (
                h for h in self.danh_sach_ho_so
                if h.ma_ho_so.upper() == ma
            ),
            None,
        )

        if hs is None:
            raise ValueError(f"Không tìm thấy hồ sơ {ma}.")

        return hs

    def ho_so_cua_hoc_bong(self, ma_hb):
        ma = str(ma_hb).strip().upper()

        return [
            h for h in self.danh_sach_ho_so
            if h.ma_hb.upper() == ma
        ]

    def co_ho_so_hoc_bong(self, ma_hb):
        return bool(self.ho_so_cua_hoc_bong(ma_hb))

    def co_ho_so_sinh_vien(self, ma_sv):
        """Dùng làm ràng buộc khi xóa sinh viên."""
        ma = str(ma_sv).strip()

        return any(
            h.ma_sv == ma for h in self.danh_sach_ho_so
        )

    def _hoc_bong(self, ma_hb):
        ma = str(ma_hb).strip().upper()

        if not ma:
            raise ValueError("Mã học bổng không được để trống.")

        hb = self.ql_hb.tim_hoc_bong(ma)

        if hb is None:
            raise ValueError("Không tìm thấy học bổng.")

        return hb

    def _so_da_duyet(self, ma_hb):
        return sum(
            h.trang_thai == HS.DA_DUYET
            for h in self.ho_so_cua_hoc_bong(ma_hb)
        )

    # ---------- Nghiệp vụ ----------

    def nop_ho_so(self, tai_khoan, ma_sv, ma_hb, diem_mon_thap_nhat,
                  ly_do="", hom_nay=None, minh_chung="",
                  tep_minh_chung=None):

        yeu_cau_quyen(tai_khoan, "nop_ho_so")

        ma_sv = str(ma_sv).strip()
        ma_hb = str(ma_hb).strip().upper()

        if not ma_sv:
            raise ValueError("Mã sinh viên không được để trống.")

        if not ma_hb:
            raise ValueError("Mã học bổng không được để trống.")

        if tai_khoan.vai_tro == SINH_VIEN and ma_sv != tai_khoan.ma_sv:
            raise LoiPhanQuyen(
                "Sinh viên chỉ được nộp hồ sơ của chính mình."
            )

        sv = self.ql_sv.lay_theo_ma(ma_sv)

        if sv is None:
            raise ValueError("Không tìm thấy sinh viên.")

        hb = self._hoc_bong(ma_hb)

        if not hb.dang_mo(hom_nay):
            raise ValueError(
                f"Không nhận hồ sơ: "
                f"học bổng {hb.trang_thai_xet(hom_nay).lower()}."
            )

        ly_do = str(ly_do or "").strip()
        minh_chung = str(minh_chung or "").strip()

        if len(ly_do) > 1000:
            raise ValueError("Lý do đăng ký không được vượt quá 1000 ký tự.")

        if len(minh_chung) > 255:
            raise ValueError("Minh chứng không được vượt quá 255 ký tự.")

        tep_minh_chung = list(tep_minh_chung or [])

        for tep in tep_minh_chung:
            kiem_tra_tep(tep)

        if hb.can_minh_chung and not (minh_chung or tep_minh_chung):
            raise ValueError(
                "Học bổng này yêu cầu cung cấp tên/mã minh chứng "
                "hoặc đính kèm tệp minh chứng."
            )

        if any(
            h.ma_sv == sv.ma_sv
            for h in self.ho_so_cua_hoc_bong(hb.ma_hoc_bong)
        ):
            raise ValueError(
                "Sinh viên đã nộp hồ sơ cho học bổng này."
            )

        # Tạo mã hồ sơ tiếp theo, bỏ qua mã cũ không đúng định dạng
        cac_so = [
            int(h.ma_ho_so[2:])
            for h in self.danh_sach_ho_so
            if h.ma_ho_so.startswith("HS")
            and h.ma_ho_so[2:].isdigit()
        ]

        so = max(cac_so, default=0) + 1

        hs = HS(
            f"HS{so:04d}",
            sv.ma_sv,
            hb.ma_hoc_bong,
            sv.gpa,
            sv.diem_ren_luyen,
            diem_mon_thap_nhat,
            hb.gia_tri,
            ly_do,
            minh_chung=minh_chung,
        )

        try:
            hs.tep_minh_chung = luu_tep_minh_chung(
                hs.ma_ho_so, tep_minh_chung
            )
        except Exception:
            xoa_tep_minh_chung(hs.ma_ho_so)
            raise

        self.danh_sach_ho_so.append(hs)

        try:
            self._luu()
        except Exception:
            self.danh_sach_ho_so.remove(hs)
            xoa_tep_minh_chung(hs.ma_ho_so)
            raise

        self.nhat_ky.ghi(
            tai_khoan.ten_dang_nhap,
            "NOP_HO_SO",
            hs.ma_sv,
            hs.ma_ho_so,
        )

        return hs

    def xep_hang(self, tai_khoan, ma_hb, hom_nay=None):
        """Xếp hạng hồ sơ sau khi hết hạn nhận hồ sơ."""
        yeu_cau_quyen(tai_khoan, "xep_hang")

        hb = self._hoc_bong(ma_hb)

        if hb.trang_thai_xet(hom_nay) != "Đã đóng":
            raise ValueError(
                "Chỉ xếp hạng sau khi đã hết hạn nhận hồ sơ."
            )

        can_xet = [
            h for h in self.ho_so_cua_hoc_bong(hb.ma_hoc_bong)
            if h.trang_thai in (
                HS.CHO_XET,
                HS.KHONG_DAT,
                HS.DE_XUAT,
                HS.DU_BI,
            )
        ]

        with self._giao_dich():
            dat = []

            for h in can_xet:
                h.diem_xet, h.chi_tiet_diem = hb.tinh_diem_xet(
                    h.gpa,
                    h.diem_ren_luyen,
                    h.diem_mon_thap_nhat,
                )

                loi = hb.kiem_tra_dieu_kien(
                    h.gpa,
                    h.diem_ren_luyen,
                    h.diem_mon_thap_nhat,
                    h.minh_chung,
                )

                if loi:
                    h.trang_thai = HS.KHONG_DAT
                    h.ghi_chu = (
                        f"Không đạt: {'; '.join(loi)} · "
                        f"Điểm xét {h.diem_xet:.2f}/100 "
                        f"({_chi_tiet_diem(h)})"
                    )
                else:
                    dat.append(h)

            dat.sort(key=_khoa_xep_hang)

            con_lai = max(
                hb.so_suat - self._so_da_duyet(hb.ma_hoc_bong),
                0,
            )

            for i, h in enumerate(dat):
                h.trang_thai = (
                    HS.DE_XUAT if i < con_lai else HS.DU_BI
                )

                h.ghi_chu = (
                    f"Hạng {i + 1} · "
                    f"Điểm xét {h.diem_xet:.2f}/100 "
                    f"({_chi_tiet_diem(h)})"
                )

                h.nguoi_de_xuat = tai_khoan.ten_dang_nhap

        self.nhat_ky.ghi(
            tai_khoan.ten_dang_nhap,
            "XEP_HANG",
            "-",
            hb.ma_hoc_bong,
        )

        return dat

    def phe_duyet(self, tai_khoan, ma_ho_so):
        yeu_cau_quyen(tai_khoan, "phe_duyet")

        hs = self.tim_ho_so(ma_ho_so)

        self._kiem_tra_khac_nguoi_de_xuat(hs, tai_khoan)

        if hs.trang_thai != HS.DE_XUAT:
            raise ValueError(
                "Chỉ phê duyệt hồ sơ đang ở trạng thái Đề xuất."
            )

        if self._so_da_duyet(hs.ma_hb) >= self._hoc_bong(hs.ma_hb).so_suat:
            raise ValueError("Học bổng đã hết suất.")

        with self._giao_dich():
            hs.trang_thai = HS.DA_DUYET
            hs.nguoi_duyet = tai_khoan.ten_dang_nhap
            hs.nguoi_duyet_ho_ten = getattr(
                tai_khoan, "ho_ten", tai_khoan.ten_dang_nhap
            )
            hs.nguoi_duyet_vai_tro = tai_khoan.vai_tro

        self.nhat_ky.ghi(
            tai_khoan.ten_dang_nhap,
            "PHE_DUYET",
            hs.ma_sv,
            hs.ma_ho_so,
        )

        return hs

    def tu_choi(self, tai_khoan, ma_ho_so, ly_do):
        """Từ chối hồ sơ và đôn người dự bị lên nếu cần."""
        yeu_cau_quyen(tai_khoan, "phe_duyet")

        hs = self.tim_ho_so(ma_ho_so)

        self._kiem_tra_khac_nguoi_de_xuat(hs, tai_khoan)

        ly_do = self._bat_buoc(
            ly_do,
            "lý do từ chối",
            toi_da=1000,
        )

        if hs.trang_thai not in (HS.DE_XUAT, HS.DU_BI):
            raise ValueError(
                "Chỉ từ chối hồ sơ đang Đề xuất hoặc Dự bị."
            )

        dang_de_xuat = hs.trang_thai == HS.DE_XUAT

        with self._giao_dich():
            hs.trang_thai = HS.TU_CHOI
            hs.ghi_chu = ly_do
            hs.nguoi_duyet = tai_khoan.ten_dang_nhap
            hs.nguoi_duyet_ho_ten = getattr(
                tai_khoan, "ho_ten", tai_khoan.ten_dang_nhap
            )
            hs.nguoi_duyet_vai_tro = tai_khoan.vai_tro

            if dang_de_xuat:
                du_bi = sorted(
                    (
                        h for h in self.ho_so_cua_hoc_bong(hs.ma_hb)
                        if h.trang_thai == HS.DU_BI
                    ),
                    key=_khoa_xep_hang,
                )

                if du_bi:
                    du_bi[0].trang_thai = HS.DE_XUAT

        self.nhat_ky.ghi(
            tai_khoan.ten_dang_nhap,
            "TU_CHOI",
            hs.ma_sv,
            f"{hs.ma_ho_so}: {ly_do}",
        )

        return hs

    # ---------- Nội bộ ----------

    @staticmethod
    def _bat_buoc(gia_tri, ten, toi_da=None):
        gia_tri = str(gia_tri or "").strip()

        if not gia_tri:
            raise ValueError(f"Phải nhập {ten}.")

        if toi_da is not None and len(gia_tri) > toi_da:
            raise ValueError(
                f"{ten.capitalize()} không được vượt quá {toi_da} ký tự."
            )

        return gia_tri

    @staticmethod
    def _kiem_tra_khac_nguoi_de_xuat(hs, tai_khoan):
        """Người đề xuất không được tự phê duyệt hoặc từ chối."""
        if (
            tai_khoan.ten_dang_nhap
            == str(hs.nguoi_de_xuat).strip().lower()
        ):
            raise ValueError(
                "Người đề xuất không được tự phê duyệt hoặc từ chối."
            )

    def _giao_dich(self):
        return _GiaoDich(self)

    def _luu(self):
        self.__luu_tru.ghi(
            [h.to_dict() for h in self.danh_sach_ho_so]
        )


class _GiaoDich:
    """Lưu sau khi thay đổi; nếu có lỗi thì trả hồ sơ về như cũ."""

    def __init__(self, xet):
        self.xet = xet

    def __enter__(self):
        self.cu = [
            (h, h.to_dict())
            for h in self.xet.danh_sach_ho_so
        ]

    def __exit__(self, loai_loi, loi, tb):
        try:
            if loai_loi is None:
                self.xet._luu()
                return False
        except Exception:
            self._hoan_tac()
            raise

        self._hoan_tac()
        return False

    def _hoan_tac(self):
        for h, du_lieu in self.cu:
            h.__dict__.update(du_lieu)