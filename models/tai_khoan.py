"""Module models/tai_khoan.py
Tài khoản đăng nhập và vai trò. Mật khẩu KHÔNG lưu dạng chữ thường:
chỉ lưu salt + mã băm PBKDF2-HMAC-SHA256.
"""

import hashlib
import hmac
import os
import re

QUAN_TRI = "quan_tri"
CAN_BO = "can_bo_ctsv"
HOI_DONG = "hoi_dong"
SINH_VIEN = "sinh_vien"

NHAN_VAI_TRO = {
    QUAN_TRI: "Quản trị viên",
    CAN_BO: "Cán bộ CTSV",
    HOI_DONG: "Hội đồng duyệt",
    SINH_VIEN: "Sinh viên",
}

SO_VONG_BAM = 200_000
DO_DAI_MAT_KHAU_TOI_THIEU = 6
TEN_DN_PATTERN = re.compile(r"^[a-z0-9_.]{3,30}$")


def chuan_mat_khau(mat_khau):
    """Kiểm tra độ dài mật khẩu; trả về chính mật khẩu nếu hợp lệ."""
    mat_khau = str(mat_khau)
    if len(mat_khau) < DO_DAI_MAT_KHAU_TOI_THIEU:
        raise ValueError(f"Mật khẩu phải có ít nhất {DO_DAI_MAT_KHAU_TOI_THIEU} ký tự.")
    return mat_khau


def bam_mat_khau(mat_khau, muoi=None):
    """Trả về (salt_hex, ma_bam_hex). Không truyền muoi -> sinh salt ngẫu nhiên mới."""
    muoi = muoi or os.urandom(16)
    ma_bam = hashlib.pbkdf2_hmac("sha256", str(mat_khau).encode("utf-8"), muoi, SO_VONG_BAM)
    return muoi.hex(), ma_bam.hex()


class TaiKhoan:
    TRUONG = ("ten_dang_nhap", "ho_ten", "vai_tro", "muoi", "mat_khau_bam", "ma_sv", "hoat_dong")

    def __init__(self, ten_dang_nhap, ho_ten, vai_tro, muoi, mat_khau_bam,
                 ma_sv="", hoat_dong=True):
        self.ten_dang_nhap = str(ten_dang_nhap).strip().lower()
        if not TEN_DN_PATTERN.match(self.ten_dang_nhap):
            raise ValueError("Tên đăng nhập dài 3-30 ký tự, chỉ gồm chữ thường không dấu, "
                             "số, '_' hoặc '.'.")
        self.ho_ten = " ".join(str(ho_ten).split())
        if not self.ho_ten:
            raise ValueError("Họ tên không được để trống.")
        if vai_tro not in NHAN_VAI_TRO:
            raise ValueError("Vai trò không hợp lệ.")
        self.vai_tro = vai_tro
        self.ma_sv = str(ma_sv).strip() if vai_tro == SINH_VIEN else ""
        if vai_tro == SINH_VIEN and not self.ma_sv:
            raise ValueError("Tài khoản sinh viên phải gắn với một mã sinh viên.")
        if not muoi or not mat_khau_bam:
            raise ValueError("Tài khoản thiếu thông tin mật khẩu.")
        self.muoi = muoi
        self.mat_khau_bam = mat_khau_bam
        self.hoat_dong = bool(hoat_dong)

    @classmethod
    def moi(cls, ten_dang_nhap, ho_ten, vai_tro, mat_khau, ma_sv=""):
        muoi, ma_bam = bam_mat_khau(chuan_mat_khau(mat_khau))
        return cls(ten_dang_nhap, ho_ten, vai_tro, muoi, ma_bam, ma_sv)

    @property
    def nhan_vai_tro(self):
        return NHAN_VAI_TRO[self.vai_tro]

    def dung_mat_khau(self, mat_khau):
        _, ma_bam = bam_mat_khau(mat_khau, bytes.fromhex(self.muoi))
        return hmac.compare_digest(ma_bam, self.mat_khau_bam)

    def dat_mat_khau(self, mat_khau_moi):
        self.muoi, self.mat_khau_bam = bam_mat_khau(chuan_mat_khau(mat_khau_moi))

    def to_dict(self):
        return {t: getattr(self, t) for t in self.TRUONG}

    @classmethod
    def from_dict(cls, data):
        try:
            return cls(**{t: data[t] for t in cls.TRUONG})
        except (KeyError, TypeError) as e:
            raise ValueError(f"Tài khoản sai định dạng: {e}") from None

    def __repr__(self):
        return f"TaiKhoan({self.ten_dang_nhap!r}, {self.vai_tro!r})"