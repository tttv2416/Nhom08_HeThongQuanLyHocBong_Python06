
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
    """Kiểm tra mật khẩu trước khi tạo hoặc thay đổi mật khẩu."""
    if not isinstance(mat_khau, str):
        raise ValueError("Mật khẩu phải là chuỗi ký tự.")

    if len(mat_khau) < DO_DAI_MAT_KHAU_TOI_THIEU:
        raise ValueError(
            f"Mật khẩu phải có ít nhất "
            f"{DO_DAI_MAT_KHAU_TOI_THIEU} ký tự."
        )

    return mat_khau


def bam_mat_khau(mat_khau, muoi=None):
    """Trả về (salt_hex, ma_bam_hex) bằng PBKDF2-HMAC-SHA256."""
    mat_khau = chuan_mat_khau(mat_khau)

    if muoi is None:
        muoi = os.urandom(16)

    if not isinstance(muoi, bytes) or len(muoi) != 16:
        raise ValueError("Salt phải là 16 byte.")

    ma_bam = hashlib.pbkdf2_hmac(
        "sha256",
        mat_khau.encode("utf-8"),
        muoi,
        SO_VONG_BAM
    )

    return muoi.hex(), ma_bam.hex()


class TaiKhoan:

    TRUONG = (
        "ten_dang_nhap",
        "ho_ten",
        "vai_tro",
        "muoi",
        "mat_khau_bam",
        "ma_sv",
        "hoat_dong"
    )

    def __init__(
        self,
        ten_dang_nhap,
        ho_ten,
        vai_tro,
        muoi,
        mat_khau_bam,
        ma_sv="",
        hoat_dong=True
    ):
        # Kiểm tra tên đăng nhập
        if not isinstance(ten_dang_nhap, str):
            raise ValueError("Tên đăng nhập phải là chuỗi.")

        self.ten_dang_nhap = ten_dang_nhap.strip().lower()

        if not TEN_DN_PATTERN.fullmatch(self.ten_dang_nhap):
            raise ValueError(
                "Tên đăng nhập dài 3-30 ký tự, chỉ gồm chữ thường không dấu, "
                "số, '_' hoặc '.'."
            )

        # Kiểm tra họ tên
        if not isinstance(ho_ten, str):
            raise ValueError("Họ tên phải là chuỗi.")

        self.ho_ten = " ".join(ho_ten.split())

        if not self.ho_ten:
            raise ValueError("Họ tên không được để trống.")

        # Kiểm tra vai trò
        if vai_tro not in NHAN_VAI_TRO:
            raise ValueError("Vai trò không hợp lệ.")

        self.vai_tro = vai_tro

        # Kiểm tra mã sinh viên
        if vai_tro == SINH_VIEN:
            if not isinstance(ma_sv, str) or not ma_sv.strip():
                raise ValueError(
                    "Tài khoản sinh viên phải gắn với một mã sinh viên."
                )

            self.ma_sv = ma_sv.strip()
        else:
            self.ma_sv = ""

        # Kiểm tra salt
        if not isinstance(muoi, str):
            raise ValueError("Salt không hợp lệ.")

        if not re.fullmatch(r"[0-9a-fA-F]{32}", muoi):
            raise ValueError("Salt phải có đúng 32 ký tự hex.")

        # Kiểm tra mã băm mật khẩu
        if not isinstance(mat_khau_bam, str):
            raise ValueError("Mã băm mật khẩu không hợp lệ.")

        if not re.fullmatch(r"[0-9a-fA-F]{64}", mat_khau_bam):
            raise ValueError("Mã băm mật khẩu phải có đúng 64 ký tự hex.")

        self.muoi = muoi.lower()
        self.mat_khau_bam = mat_khau_bam.lower()

        # Kiểm tra trạng thái tài khoản
        if not isinstance(hoat_dong, bool):
            raise ValueError("Trạng thái hoạt động phải là True hoặc False.")

        self.hoat_dong = hoat_dong

    @classmethod
    def moi(cls, ten_dang_nhap, ho_ten, vai_tro, mat_khau, ma_sv=""):
        """Tạo tài khoản mới và tự động băm mật khẩu."""
        muoi, ma_bam = bam_mat_khau(
            chuan_mat_khau(mat_khau)
        )

        return cls(
            ten_dang_nhap,
            ho_ten,
            vai_tro,
            muoi,
            ma_bam,
            ma_sv
        )

    @property
    def nhan_vai_tro(self):
        return NHAN_VAI_TRO[self.vai_tro]

    def dung_mat_khau(self, mat_khau):
        """Kiểm tra mật khẩu nhập vào có khớp mã băm đã lưu không."""
        if not isinstance(mat_khau, str):
            return False

        ma_bam = hashlib.pbkdf2_hmac(
            "sha256",
            mat_khau.encode("utf-8"),
            bytes.fromhex(self.muoi),
            SO_VONG_BAM
        ).hex()

        return hmac.compare_digest(
            ma_bam,
            self.mat_khau_bam
        )

    def dat_mat_khau(self, mat_khau_moi):
        """Thay đổi mật khẩu và tạo salt mới."""
        self.muoi, self.mat_khau_bam = bam_mat_khau(
            chuan_mat_khau(mat_khau_moi)
        )

    def to_dict(self):
        """Chuyển tài khoản thành dictionary để lưu JSON."""
        return {
            t: getattr(self, t)
            for t in self.TRUONG
        }

    @classmethod
    def from_dict(cls, data):
        """Đọc tài khoản từ dictionary."""
        if not isinstance(data, dict):
            raise ValueError("Dữ liệu tài khoản phải là dictionary.")

        try:
            return cls(**{
                t: data[t]
                for t in cls.TRUONG
            })
        except (KeyError, TypeError) as e:
            raise ValueError(
                f"Tài khoản sai định dạng: {e}"
            ) from None

    def __repr__(self):
        return f"TaiKhoan({self.ten_dang_nhap!r}, {self.vai_tro!r})"
