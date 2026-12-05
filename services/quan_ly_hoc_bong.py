"""Quản lý danh sách học bổng.

Thêm/sửa/xóa nhận `tai_khoan` (đã đăng nhập) và kiểm tra quyền "sua_hoc_bong" ngay ở đây,
giống XetDuyetHocBong, để không chỉ dựa vào việc ẩn nút trên giao diện.
"""

import math
import os
import re

from config import DUONG_DAN_HOC_BONG
from models.hoc_bong import HocBong
from services.luu_tru_json import LuuTruJSON
from services.nhat_ky import NhatKy
from services.phan_quyen import yeu_cau_quyen


class QuanLyHocBong:
    def __init__(self, duong_dan=DUONG_DAN_HOC_BONG, nhat_ky=None):
        """nhat_ky: None -> nhat_ky.log cạnh file dữ liệu; False -> tắt; hoặc đối tượng NhatKy."""
        self.__luu_tru = LuuTruJSON(duong_dan)
        self.danh_sach = []
        if nhat_ky is False:
            self.nhat_ky = None
        elif nhat_ky is None:
            self.nhat_ky = NhatKy(os.path.join(os.path.dirname(duong_dan), "nhat_ky.log"))
        else:
            self.nhat_ky = nhat_ky
        self.doc_du_lieu()

    def doc_du_lieu(self):
        try:
            self.danh_sach = [HocBong.from_dict(d) for d in self.__luu_tru.doc()]
        except (KeyError, TypeError) as e:
            raise ValueError(f"File học bổng sai định dạng (thiếu trường {e}).") from None

    def luu_du_lieu(self):
        self.__luu_tru.ghi([hb.to_dict() for hb in self.danh_sach])

    def _ghi_nhat_ky(self, tai_khoan, hanh_dong, ma, chi_tiet=""):
        if self.nhat_ky is not None:
            self.nhat_ky.ghi(tai_khoan.ten_dang_nhap, hanh_dong, ma, chi_tiet)

    @staticmethod
    def _kiem_tra(hb):
        hb.ma_hoc_bong = str(hb.ma_hoc_bong).strip().upper()
        hb.ten_hoc_bong = str(hb.ten_hoc_bong).strip()

        if not re.fullmatch(r"[A-Z0-9_-]{2,20}", hb.ma_hoc_bong):
            raise ValueError(
                "Mã học bổng phải dài 2-20 ký tự, chỉ gồm chữ in hoa, số, '_' hoặc '-'."
            )

        if not 3 <= len(hb.ten_hoc_bong) <= 150:
            raise ValueError("Tên học bổng phải dài từ 3 đến 150 ký tự.")

        cac_truong_chu = {
            "Loại học bổng": (hb.loai, 100),
            "Đối tượng": (hb.doi_tuong, 200),
            "Yêu cầu": (hb.yeu_cau, 500),
            "Căn cứ": (hb.can_cu, 1000),
        }

        for ten, (gia_tri, gioi_han) in cac_truong_chu.items():
            if not isinstance(gia_tri, str):
                raise ValueError(f"{ten} phải là văn bản.")
            if len(gia_tri.strip()) > gioi_han:
                raise ValueError(f"{ten} không được vượt quá {gioi_han} ký tự.")

        def doc_so(gia_tri, ten):
            if isinstance(gia_tri, bool):
                raise ValueError(f"{ten} phải là số hợp lệ.")
            try:
                so = float(gia_tri)
            except (ValueError, TypeError):
                raise ValueError(f"{ten} phải là số hợp lệ.") from None

            if not math.isfinite(so):
                raise ValueError(f"{ten} không được là NaN hoặc vô cực.")
            return so

        hb.gia_tri = doc_so(hb.gia_tri, "Giá trị học bổng")
        hb.gpa_toi_thieu = doc_so(hb.gpa_toi_thieu, "GPA tối thiểu")
        hb.diem_ren_luyen_toi_thieu = doc_so(
            hb.diem_ren_luyen_toi_thieu, "Điểm rèn luyện tối thiểu"
        )
        hb.diem_mon_toi_thieu = doc_so(
            hb.diem_mon_toi_thieu, "Điểm môn tối thiểu"
        )

        so_suat = doc_so(hb.so_suat, "Số suất")
        if not so_suat.is_integer():
            raise ValueError("Số suất phải là số nguyên.")
        hb.so_suat = int(so_suat)

        if hb.gia_tri <= 0:
            raise ValueError("Giá trị học bổng phải lớn hơn 0.")
        if hb.so_suat < 1:
            raise ValueError("Số suất học bổng phải ít nhất là 1.")
        if not 0 <= hb.gpa_toi_thieu <= 4:
            raise ValueError("GPA tối thiểu phải từ 0 đến 4.")
        if not 0 <= hb.diem_ren_luyen_toi_thieu <= 100:
            raise ValueError("Điểm rèn luyện tối thiểu phải từ 0 đến 100.")
        if not 0 <= hb.diem_mon_toi_thieu <= 10:
            raise ValueError("Điểm môn tối thiểu phải từ 0 đến 10.")

        trong_so = (
            doc_so(hb.trong_so_gpa, "Trọng số GPA"),
            doc_so(hb.trong_so_ren_luyen, "Trọng số rèn luyện"),
            doc_so(hb.trong_so_mon, "Trọng số môn học"),
        )

        if any(trong < 0 or trong > 100 for trong in trong_so):
            raise ValueError("Mỗi trọng số phải nằm trong khoảng 0–100%.")

        if abs(sum(trong_so) - 100.0) > 0.01:
            raise ValueError("Tổng trọng số GPA, ĐRL và môn thấp nhất phải bằng 100%.")

        hb.trong_so_gpa, hb.trong_so_ren_luyen, hb.trong_so_mon = trong_so

        bd = str(hb.ngay_bat_dau).strip()
        kt = str(hb.ngay_ket_thuc).strip()

        if bd or kt:
            if not (bd and kt):
                raise ValueError(
                    "Phải nhập cả ngày bắt đầu và ngày kết thúc "
                    "(hoặc để trống cả hai)."
                )

            try:
                d1, d2 = hb.doc_ngay(bd), hb.doc_ngay(kt)
            except ValueError:
                raise ValueError(
                    "Ngày phải theo dạng dd/mm/yyyy, ví dụ 25/12/2026."
                ) from None

            if d1 > d2:
                raise ValueError("Ngày bắt đầu phải trước ngày kết thúc.")

            hb.ngay_bat_dau, hb.ngay_ket_thuc = bd, kt

    def tim_hoc_bong(self, ma_hoc_bong):
        ma = str(ma_hoc_bong).strip().upper()
        return next(
            (hb for hb in self.danh_sach if hb.ma_hoc_bong == ma),
            None
        )
    def them_hoc_bong(self, tai_khoan, hoc_bong):
        yeu_cau_quyen(tai_khoan, "sua_hoc_bong")
        self._kiem_tra(hoc_bong)
        if self.tim_hoc_bong(hoc_bong.ma_hoc_bong):
            raise ValueError("Mã học bổng đã tồn tại.")
        self._thay_danh_sach(self.danh_sach + [hoc_bong])
        self._ghi_nhat_ky(tai_khoan, "THEM_HOC_BONG", hoc_bong.ma_hoc_bong, hoc_bong.ten_hoc_bong)

    def sua_hoc_bong(self, tai_khoan, hoc_bong):
        """Thay học bổng cùng mã bằng đối tượng mới."""
        yeu_cau_quyen(tai_khoan, "sua_hoc_bong")
        self._kiem_tra(hoc_bong)
        if self.tim_hoc_bong(hoc_bong.ma_hoc_bong) is None:
            raise ValueError("Không tìm thấy học bổng.")
        self._thay_danh_sach([hoc_bong if hb.ma_hoc_bong == hoc_bong.ma_hoc_bong else hb
                              for hb in self.danh_sach])
        self._ghi_nhat_ky(tai_khoan, "SUA_HOC_BONG", hoc_bong.ma_hoc_bong, hoc_bong.ten_hoc_bong)

    def xoa_hoc_bong(self, tai_khoan, ma_hoc_bong, co_ho_so=None):
        yeu_cau_quyen(tai_khoan, "sua_hoc_bong")
        hb = self.tim_hoc_bong(ma_hoc_bong)
        if hb is None:
            raise ValueError("Không tìm thấy học bổng.")
        if co_ho_so and co_ho_so(hb.ma_hoc_bong):
            raise ValueError("Học bổng đã có hồ sơ, không được xóa.")
        self._thay_danh_sach([x for x in self.danh_sach if x is not hb])
        self._ghi_nhat_ky(tai_khoan, "XOA_HOC_BONG", hb.ma_hoc_bong, hb.ten_hoc_bong)

    def _thay_danh_sach(self, moi):
        cu, self.danh_sach = self.danh_sach, moi
        try:
            self.luu_du_lieu()
        except Exception:
            self.danh_sach = cu  # ghi lỗi thì hoàn tác
            raise

    def hien_thi_danh_sach(self):
        if not self.danh_sach:
            print("Danh sách học bổng trống!")
        for hb in self.danh_sach:
            hb.hien_thi()
            print("------------------------")

    def tong_quy(self):
        return sum(hb.tong_gia_tri for hb in self.danh_sach)

    def tong_so_suat(self):
        return sum(hb.so_suat for hb in self.danh_sach)