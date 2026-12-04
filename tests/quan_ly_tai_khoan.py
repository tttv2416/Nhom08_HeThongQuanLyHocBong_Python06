"""Module services/quan_ly_tai_khoan.py
Đăng nhập + quản lý tài khoản (chỉ Quản trị viên được tạo/khóa/xóa/đặt lại mật khẩu).
Dữ liệu lưu cạnh file hồ sơ: tai_khoan.json.
"""

import os
import time

from config import DUONG_DAN_HO_SO
from models.tai_khoan import QUAN_TRI, SINH_VIEN, TaiKhoan, bam_mat_khau, chuan_mat_khau
from services.luu_tru_json import LuuTruJSON
from services.nhat_ky import NhatKy
from services.phan_quyen import yeu_cau_quyen

DUONG_DAN_TAI_KHOAN = os.path.join(os.path.dirname(DUONG_DAN_HO_SO), "tai_khoan.json")
SO_LAN_SAI_TOI_DA = 5
THOI_GIAN_KHOA_GIAY = 60


class QuanLyTaiKhoan:
    def __init__(self, duong_dan=DUONG_DAN_TAI_KHOAN, ql_sv=None, nhat_ky=None):
        """ql_sv: QuanLySinhVien để kiểm tra mã SV khi tạo tài khoản sinh viên (có thể None).
        nhat_ky: None -> nhat_ky.log cạnh file dữ liệu; False -> tắt; hoặc đối tượng NhatKy."""
        self.__luu_tru = LuuTruJSON(duong_dan)
        self.__ds = {}
        self.ql_sv = ql_sv
        self.loi_khi_tai = []
        self.can_khoi_tao_admin = False
        self._sai = {}  # ten -> (số lần sai, thời điểm hết khóa)
        if nhat_ky is False:
            self.nhat_ky = None
        elif nhat_ky is None:
            self.nhat_ky = NhatKy(os.path.join(os.path.dirname(duong_dan), "nhat_ky.log"))
        else:
            self.nhat_ky = nhat_ky
        self._tai()

    # ---------- nội bộ ----------
    def _ghi_nhat_ky(self, nguoi, hanh_dong, doi_tuong, chi_tiet=""):
        if self.nhat_ky is not None:
            self.nhat_ky.ghi(nguoi, hanh_dong, doi_tuong, chi_tiet)

    def _tai(self):
        ban_ghi = self.__luu_tru.doc()
        for i, d in enumerate(ban_ghi, start=1):
            try:
                tk = TaiKhoan.from_dict(d)
            except ValueError as e:
                self.loi_khi_tai.append(f"Tài khoản #{i}: {e}")
                continue
            self.__ds[tk.ten_dang_nhap] = tk
        if not ban_ghi:
            self.can_khoi_tao_admin = True
        elif not self.__ds:
            raise ValueError("File tài khoản có dữ liệu nhưng không có tài khoản hợp lệ.")

    def _luu(self):
        self.__luu_tru.ghi([t.to_dict() for t in self.__ds.values()])

    def _ap_dung(self, thay_doi):
        """Chạy thay đổi rồi lưu; nếu ghi file lỗi thì trả mọi tài khoản về như cũ."""
        snap = [(t, t.to_dict()) for t in self.__ds.values()]
        thay_doi()
        try:
            self._luu()
        except Exception:
            self.__ds = {}
            for t, d in snap:
                t.__dict__.update(d)
                self.__ds[t.ten_dang_nhap] = t
            raise

    def _con_quan_tri_khac(self, tk):
        return any(t is not tk and t.vai_tro == QUAN_TRI and t.hoat_dong
                   for t in self.__ds.values())

    def _lay_bat_buoc(self, ten):
        tk = self.lay(ten)
        if tk is None:
            raise ValueError(f"Không tìm thấy tài khoản {ten}.")
        return tk

    # ---------- đăng nhập ----------
    def khoi_tao_quan_tri(self, mat_khau):
        """Tạo tài khoản quản trị đầu tiên sau khi người dùng tự đặt mật khẩu."""
        if not self.can_khoi_tao_admin or self.__ds:
            raise ValueError("Tài khoản quản trị đã được khởi tạo.")
        if self.__luu_tru.doc():
            raise ValueError("File tài khoản vừa thay đổi; hãy khởi động lại ứng dụng.")
        admin = TaiKhoan.moi("admin", "Quản trị viên", QUAN_TRI, mat_khau)
        self._ap_dung(lambda: self.__ds.__setitem__(admin.ten_dang_nhap, admin))
        self.can_khoi_tao_admin = False
        self._ghi_nhat_ky("admin", "KHOI_TAO_QUAN_TRI", "admin")
        return admin

    def lay(self, ten):
        return self.__ds.get(str(ten).strip().lower())

    def dang_nhap(self, ten, mat_khau):
        ten = str(ten).strip().lower()
        so_sai, het_khoa = self._sai.get(ten, (0, 0.0))
        if so_sai >= SO_LAN_SAI_TOI_DA:
            if time.monotonic() < het_khoa:
                raise ValueError("Nhập sai quá nhiều lần. Thử lại sau "
                                 f"{int(het_khoa - time.monotonic()) + 1} giây.")
            so_sai = 0
        tk = self.__ds.get(ten)
        if tk is None:
            bam_mat_khau(mat_khau)  # thời gian xử lý tương đương, không lộ tên có tồn tại hay không
        if tk is None or not tk.dung_mat_khau(mat_khau):
            self._sai[ten] = (so_sai + 1, time.monotonic() + THOI_GIAN_KHOA_GIAY)
            self._ghi_nhat_ky(ten or "-", "DANG_NHAP_SAI", "-")
            raise ValueError("Sai tên đăng nhập hoặc mật khẩu.")
        if not tk.hoat_dong:
            raise ValueError("Tài khoản đã bị khóa. Hãy liên hệ quản trị viên.")
        self._sai.pop(ten, None)
        self._ghi_nhat_ky(tk.ten_dang_nhap, "DANG_NHAP", "-")
        return tk

    def doi_mat_khau(self, tai_khoan, mat_khau_cu, mat_khau_moi):
        """Người dùng tự đổi mật khẩu của mình (phải nhập đúng mật khẩu cũ)."""
        tk = self.lay(getattr(tai_khoan, "ten_dang_nhap", ""))
        if tk is None or not tk.dung_mat_khau(mat_khau_cu):
            raise ValueError("Mật khẩu hiện tại không đúng.")
        chuan_mat_khau(mat_khau_moi)
        self._ap_dung(lambda: tk.dat_mat_khau(mat_khau_moi))
        self._ghi_nhat_ky(tk.ten_dang_nhap, "DOI_MAT_KHAU", tk.ten_dang_nhap)

    # ---------- quản trị ----------
    def danh_sach(self, nguoi):
        yeu_cau_quyen(nguoi, "quan_ly_tai_khoan")
        return sorted(self.__ds.values(), key=lambda t: t.ten_dang_nhap)

    def tao_tai_khoan(self, nguoi, ten, ho_ten, vai_tro, mat_khau, ma_sv=""):
        yeu_cau_quyen(nguoi, "quan_ly_tai_khoan")
        tk = TaiKhoan.moi(ten, ho_ten, vai_tro, mat_khau, ma_sv)
        if tk.ten_dang_nhap in self.__ds:
            raise ValueError("Tên đăng nhập đã tồn tại.")
        if vai_tro == SINH_VIEN:
            if self.ql_sv is not None and not self.ql_sv.ton_tai(tk.ma_sv):
                raise ValueError(f"Không có sinh viên mã {tk.ma_sv}.")
            if any(t.vai_tro == SINH_VIEN and t.ma_sv == tk.ma_sv for t in self.__ds.values()):
                raise ValueError("Sinh viên này đã có tài khoản.")
        self._ap_dung(lambda: self.__ds.__setitem__(tk.ten_dang_nhap, tk))
        self._ghi_nhat_ky(nguoi.ten_dang_nhap, "TAO_TAI_KHOAN", tk.ten_dang_nhap, tk.nhan_vai_tro)
        return tk

    def dat_lai_mat_khau(self, nguoi, ten, mat_khau_moi):
        yeu_cau_quyen(nguoi, "quan_ly_tai_khoan")
        tk = self._lay_bat_buoc(ten)
        chuan_mat_khau(mat_khau_moi)
        self._ap_dung(lambda: tk.dat_mat_khau(mat_khau_moi))
        self._ghi_nhat_ky(nguoi.ten_dang_nhap, "DAT_LAI_MAT_KHAU", tk.ten_dang_nhap)

    def dat_trang_thai(self, nguoi, ten, hoat_dong):
        yeu_cau_quyen(nguoi, "quan_ly_tai_khoan")
        tk = self._lay_bat_buoc(ten)
        if not hoat_dong:
            if tk.ten_dang_nhap == nguoi.ten_dang_nhap:
                raise ValueError("Không thể tự khóa tài khoản của chính mình.")
            if tk.vai_tro == QUAN_TRI and not self._con_quan_tri_khac(tk):
                raise ValueError("Phải còn ít nhất một quản trị viên đang hoạt động.")
        self._ap_dung(lambda: setattr(tk, "hoat_dong", bool(hoat_dong)))
        self._ghi_nhat_ky(nguoi.ten_dang_nhap, "MO_KHOA" if hoat_dong else "KHOA", tk.ten_dang_nhap)

    def xoa(self, nguoi, ten):
        yeu_cau_quyen(nguoi, "quan_ly_tai_khoan")
        tk = self._lay_bat_buoc(ten)
        if tk.ten_dang_nhap == nguoi.ten_dang_nhap:
            raise ValueError("Không thể tự xóa tài khoản của chính mình.")
        if tk.vai_tro == QUAN_TRI and not self._con_quan_tri_khac(tk):
            raise ValueError("Phải còn ít nhất một quản trị viên đang hoạt động.")
        self._ap_dung(lambda: self.__ds.pop(tk.ten_dang_nhap))
        self._ghi_nhat_ky(nguoi.ten_dang_nhap, "XOA_TAI_KHOAN", tk.ten_dang_nhap)