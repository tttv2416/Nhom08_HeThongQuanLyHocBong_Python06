"""Module services/quan_ly_tai_khoan.py
Đăng nhập + quản lý tài khoản (chỉ Quản trị viên được tạo/khóa/xóa/đặt lại mật khẩu).
Dữ liệu lưu cạnh file hồ sơ: tai_khoan.json.
"""

import csv
import hashlib
import os
import secrets
import time

from config import DUONG_DAN_HO_SO
from models.tai_khoan import QUAN_TRI, SINH_VIEN, TaiKhoan, bam_mat_khau, chuan_mat_khau
from services.luu_tru_json import LuuTruJSON, LoiFileError
from services.nhat_ky import NhatKy
from services.phan_quyen import yeu_cau_quyen

DUONG_DAN_TAI_KHOAN = os.path.join(os.path.dirname(DUONG_DAN_HO_SO), "tai_khoan.json")
SO_LAN_SAI_TOI_DA = 5
THOI_GIAN_KHOA_GIAY = 60
SO_LAN_SAI_MA_KICH_HOAT_TOI_DA = 5
THOI_GIAN_KHOA_MA_KICH_HOAT_GIAY = 60
SO_NGAY_HAN_MA_KICH_HOAT_MAC_DINH = 14
ALPHABET_MA_KICH_HOAT = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"
DO_DAI_MA_KICH_HOAT = 16


class QuanLyTaiKhoan:
    def __init__(self, duong_dan=DUONG_DAN_TAI_KHOAN, ql_sv=None, nhat_ky=None):
        """ql_sv: QuanLySinhVien để kiểm tra mã SV khi tạo tài khoản sinh viên (có thể None).
        nhat_ky: None -> nhat_ky.log cạnh file dữ liệu; False -> tắt; hoặc đối tượng NhatKy."""
        self.__luu_tru = LuuTruJSON(duong_dan)
        self.__ds = {}
        self.ql_sv = ql_sv
        self.__luu_ma_kich_hoat = LuuTruJSON(
            os.path.join(os.path.dirname(os.path.abspath(duong_dan)), "ma_kich_hoat.json")
        )
        self.__ds_ma_kich_hoat = {}
        self.loi_khi_tai = []
        self.can_khoi_tao_admin = False
        self._sai = {}  # ten -> (số lần sai, thời điểm hết khóa)
        self._sai_ma_kich_hoat = {}  # mã SV -> (số lần sai, thời điểm hết khóa)
        if nhat_ky is False:
            self.nhat_ky = None
        elif nhat_ky is None:
            self.nhat_ky = NhatKy(os.path.join(os.path.dirname(duong_dan), "nhat_ky.log"))
        else:
            self.nhat_ky = nhat_ky
        self._tai()
        self._tai_ma_kich_hoat()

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

    def _tai_ma_kich_hoat(self):
        """Chỉ nạp bản băm và trạng thái mã; mã gốc không được lưu trên đĩa."""
        for ban_ghi in self.__luu_ma_kich_hoat.doc():
            if not isinstance(ban_ghi, dict):
                continue
            ma_sv = str(ban_ghi.get("ma_sv", "")).strip()
            ma_bam = str(ban_ghi.get("ma_bam", "")).lower()
            het_han = ban_ghi.get("het_han")
            if (not ma_sv or len(ma_bam) != 64
                    or any(c not in "0123456789abcdef" for c in ma_bam)
                    or not isinstance(het_han, (int, float))):
                continue
            self.__ds_ma_kich_hoat[ma_sv] = {
                "ma_bam": ma_bam,
                "het_han": float(het_han),
                "da_dung": bool(ban_ghi.get("da_dung", False)),
            }

    def _luu_ds_ma_kich_hoat(self):
        self.__luu_ma_kich_hoat.ghi([
            {"ma_sv": ma_sv, **ban_ghi}
            for ma_sv, ban_ghi in sorted(self.__ds_ma_kich_hoat.items())
        ])

    @staticmethod
    def _chuan_ma_kich_hoat(ma):
        return "".join(
            c for c in str(ma).upper() if c not in "- \t\r\n"
        )

    @staticmethod
    def _bam_ma_kich_hoat(ma):
        return hashlib.sha256(ma.encode("ascii")).hexdigest()

    @staticmethod
    def _tao_ma_kich_hoat():
        """Mã 80-bit, chia nhóm để dễ đọc; chỉ trả mã rõ một lần khi cấp."""
        phan = "".join(secrets.choice(ALPHABET_MA_KICH_HOAT)
                       for _ in range(DO_DAI_MA_KICH_HOAT))
        return "-".join(phan[i:i + 4] for i in range(0, len(phan), 4))

    def danh_sach_ma_kich_hoat(self, nguoi):
        """Trả danh sách mã đã cấp cho quản trị viên, kèm tên SV và trạng thái."""
        yeu_cau_quyen(nguoi, "quan_ly_tai_khoan")
        if self.ql_sv is None:
            raise ValueError("Chưa kết nối danh sách sinh viên.")

        sinh_vien_theo_ma = {sv.ma_sv: sv for sv in self.ql_sv.danh_sach()}
        now = time.time()
        ket_qua = []
        for ma_sv, ban_ghi in self.__ds_ma_kich_hoat.items():
            sv = sinh_vien_theo_ma.get(ma_sv)
            if ban_ghi["da_dung"]:
                trang_thai = "Đã dùng"
            elif ban_ghi["het_han"] <= now:
                trang_thai = "Hết hạn"
            else:
                trang_thai = "Chưa sử dụng"
            ket_qua.append({
                "ma_sv": ma_sv,
                "ho_ten": sv.ho_ten if sv is not None else "Không còn trong danh sách",
                "het_han": time.strftime(
                    "%d/%m/%Y", time.localtime(ban_ghi["het_han"])
                ),
                "trang_thai": trang_thai,
            })
        return sorted(
            ket_qua,
            key=lambda dong: (dong["ho_ten"].casefold(), dong["ma_sv"]),
        )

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

    def tao_ma_kich_hoat_hang_loat(
        self, nguoi, thoi_han_ngay=SO_NGAY_HAN_MA_KICH_HOAT_MAC_DINH
    ):
        """Cấp mã mới cho sinh viên chưa có tài khoản; mã cũ của họ bị thay thế."""
        yeu_cau_quyen(nguoi, "quan_ly_tai_khoan")
        if self.ql_sv is None:
            raise ValueError("Chưa kết nối danh sách sinh viên.")
        if isinstance(thoi_han_ngay, bool) or not isinstance(thoi_han_ngay, int):
            raise ValueError("Hạn dùng phải là số ngày nguyên.")
        if not 1 <= thoi_han_ngay <= 90:
            raise ValueError("Hạn dùng mã kích hoạt phải từ 1 đến 90 ngày.")

        ds_sv = self.ql_sv.danh_sach()
        da_co_tai_khoan = {
            tk.ma_sv for tk in self.__ds.values()
            if tk.vai_tro == SINH_VIEN
        }
        chua_co_tai_khoan = [sv for sv in ds_sv if sv.ma_sv not in da_co_tai_khoan]
        if not chua_co_tai_khoan:
            raise ValueError("Không có sinh viên nào cần cấp mã kích hoạt.")

        het_han = time.time() + thoi_han_ngay * 24 * 60 * 60
        ma_da_tao = set()
        danh_sach = []
        ban_cu = {ma: dict(d) for ma, d in self.__ds_ma_kich_hoat.items()}
        for sv in chua_co_tai_khoan:
            ma = self._tao_ma_kich_hoat()
            while ma in ma_da_tao:
                ma = self._tao_ma_kich_hoat()
            ma_da_tao.add(ma)
            ma_chuan = self._chuan_ma_kich_hoat(ma)
            self.__ds_ma_kich_hoat[sv.ma_sv] = {
                "ma_bam": self._bam_ma_kich_hoat(ma_chuan),
                "het_han": het_han,
                "da_dung": False,
            }
            danh_sach.append({
                "ma_sv": sv.ma_sv,
                "ho_ten": sv.ho_ten,
                "ma_kich_hoat": ma,
                "het_han": time.strftime("%d/%m/%Y", time.localtime(het_han)),
            })
        try:
            self._luu_ds_ma_kich_hoat()
        except Exception:
            self.__ds_ma_kich_hoat = ban_cu
            raise
        self._ghi_nhat_ky(
            nguoi.ten_dang_nhap,
            "TAO_MA_KICH_HOAT",
            "-",
            f"Cấp {len(danh_sach)} mã, hạn {thoi_han_ngay} ngày",
        )
        return danh_sach

    def xuat_ma_kich_hoat_csv(self, nguoi, danh_sach, duong_dan):
        """Xuất mã rõ để quản trị viên phân phối qua kênh chính thức của trường."""
        yeu_cau_quyen(nguoi, "quan_ly_tai_khoan")
        try:
            thu_muc = os.path.dirname(str(duong_dan))
            if thu_muc:
                os.makedirs(thu_muc, exist_ok=True)
            with open(duong_dan, "w", encoding="utf-8-sig", newline="") as tep:
                ghi = csv.writer(tep)
                ghi.writerow(("Mã sinh viên", "Họ và tên", "Mã kích hoạt", "Hạn dùng"))
                for dong in danh_sach:
                    ghi.writerow((
                        dong["ma_sv"], dong["ho_ten"],
                        dong["ma_kich_hoat"], dong["het_han"],
                    ))
        except PermissionError:
            raise LoiFileError(
                f"Không có quyền ghi file '{duong_dan}'. Hãy chọn vị trí khác."
            ) from None
        except OSError as e:
            raise LoiFileError(f"Không thể ghi file '{duong_dan}': {e}") from e

    def kich_hoat_tai_khoan(self, ma_sv, ma_kich_hoat, ten_dang_nhap, mat_khau):
        """Sinh viên tự tạo tài khoản bằng mã riêng đã được phân phối trước."""
        if self.ql_sv is None:
            raise ValueError("Chưa kết nối danh sách sinh viên.")

        ma_sv = str(ma_sv).strip()
        ma_nhap = "".join(
            c for c in str(ma_kich_hoat).strip()
            if c not in "- \t\r\n"
        )
        if (
            len(ma_nhap) == 64
            and all(c in "0123456789abcdefABCDEF" for c in ma_nhap)
        ):
            raise ValueError(
                "Bạn đã nhập mã băm. Mã băm chỉ để quản trị viên đối chiếu; "
                "hãy nhập mã kích hoạt gốc 16 ký tự trong file CSV được cấp riêng."
            )

        now = time.monotonic()
        so_sai, het_khoa = self._sai_ma_kich_hoat.get(ma_sv, (0, 0.0))
        if so_sai >= SO_LAN_SAI_MA_KICH_HOAT_TOI_DA and now < het_khoa:
            raise ValueError(
                "Nhập mã sai quá nhiều lần. Thử lại sau "
                f"{int(het_khoa - now) + 1} giây."
            )
        if now >= het_khoa:
            so_sai = 0

        sv = self.ql_sv.lay_theo_ma(ma_sv)
        ban_ghi = self.__ds_ma_kich_hoat.get(ma_sv)
        ma_chuan = self._chuan_ma_kich_hoat(ma_kich_hoat)
        hop_le_hinh_thuc = (
            len(ma_chuan) == DO_DAI_MA_KICH_HOAT
            and all(c in ALPHABET_MA_KICH_HOAT for c in ma_chuan)
        )
        ma_bam = self._bam_ma_kich_hoat(ma_chuan) if hop_le_hinh_thuc else ""
        ma_dung = bool(
            sv is not None
            and ban_ghi is not None
            and not ban_ghi["da_dung"]
            and ban_ghi["het_han"] > time.time()
            and hop_le_hinh_thuc
            and secrets.compare_digest(ma_bam, ban_ghi["ma_bam"])
        )
        if not ma_dung:
            self._sai_ma_kich_hoat[ma_sv] = (
                so_sai + 1,
                now + THOI_GIAN_KHOA_MA_KICH_HOAT_GIAY,
            )
            self._ghi_nhat_ky(ma_sv or "-", "KICH_HOAT_SAI", ma_sv or "-")
            raise ValueError(
                "Thông tin không hợp lệ: mã SV cần có trong danh sách; mã kích hoạt trong "
                "file CSV phải còn hạn, chưa dùng và chưa bị thay khi cấp lại."
            )

        if any(t.vai_tro == SINH_VIEN and t.ma_sv == ma_sv
               for t in self.__ds.values()):
            raise ValueError("Mã kích hoạt không hợp lệ hoặc sinh viên đã có tài khoản.")
        tk = TaiKhoan.moi(ten_dang_nhap, sv.ho_ten, SINH_VIEN, mat_khau, ma_sv)
        if tk.ten_dang_nhap in self.__ds:
            raise ValueError("Tên đăng nhập đã tồn tại.")

        # Đánh dấu mã đã dùng trước khi lưu tài khoản; nếu lưu tài khoản thất bại,
        # cố gắng khôi phục mã để sinh viên có thể thử lại.
        ban_ghi_cu = dict(ban_ghi)
        ban_ghi["da_dung"] = True
        try:
            self._luu_ds_ma_kich_hoat()
        except Exception:
            ban_ghi.update(ban_ghi_cu)
            raise
        try:
            self._ap_dung(lambda: self.__ds.__setitem__(tk.ten_dang_nhap, tk))
        except Exception:
            ban_ghi.update(ban_ghi_cu)
            try:
                self._luu_ds_ma_kich_hoat()
            except Exception:
                # Giữ trạng thái đã dùng trong bộ nhớ nếu không thể ghi hoàn tác.
                ban_ghi["da_dung"] = True
            raise

        self._sai_ma_kich_hoat.pop(ma_sv, None)
        self._ghi_nhat_ky(tk.ten_dang_nhap, "KICH_HOAT_TAI_KHOAN", ma_sv)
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