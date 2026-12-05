"""Module ui/cua_so_chinh.py
Người phụ trách: Nguyễn Thị Đông Phương - 2044240275

Cửa sổ chính dùng chung cho toàn hệ thống quản lý học bổng:
- Thanh bên trái: điều hướng giữa các chức năng.
- Vùng nội dung: mỗi chức năng là một trang (Frame) riêng.
- Các trang sinh viên, hồ sơ, học bổng, phân quyền và báo cáo được nhúng trong cửa sổ này.
- Danh mục và thao tác được lọc theo vai trò của tài khoản đã đăng nhập.

Chạy: python -m ui.cua_so_chinh
"""

import tkinter as tk
from tkinter import messagebox, ttk

from models.tai_khoan import SINH_VIEN
from services.phan_quyen import co_quyen
from services.luu_tru_json import LoiFileError
from services.quan_ly_hoc_bong import QuanLyHocBong
from services.quan_ly_sinh_vien import QuanLySinhVien
from services.thong_ke_sinh_vien import tong_quan
from services.xet_duyet import XetDuyetHocBong
from ui.bao_cao_frame import BaoCaoFrame
from ui.cua_so_thong_ke import CuaSoThongKe
from ui.duyet_hoc_bong_frame import DuyetHocBongFrame
from ui.hoc_bong_frame import HocBongFrame
from ui.ho_so_frame import HoSoFrame
from ui.phan_quyen_frame import PhanQuyenFrame
from ui.score_meter import ScoreMeter
from ui.sinh_vien_frame import SinhVienFrame
from ui.tai_khoan_frame import TaiKhoanFrame
from ui.hoc_bong_huit_frame import HocBongHUITFrame
from ui.theme import (FONT, FONT_DAM_NHO, FONT_NHO, FONT_SO_LON, FONT_TIEU_DE, FONT_TIEU_DE_THE,
                      KHOANG, MAU_CHINH, MAU_CHU, MAU_CHU_PHU, MAU_HEADER,
                      MAU_HEADER_PHU, MAU_NEN, MAU_THE, tao_the)

RONG_THANH_BEN = 220
MAU_MENU_CHU = "#CBD5E1"
from services.quan_ly_tai_khoan import QuanLyTaiKhoan
from ui.dang_nhap import dang_nhap
# (khóa trang, nhãn trên thanh bên, quyền để mở trang)
DANH_MUC = (
    ("tong_quan", "Tổng quan", None),
    ("hoc_bong_huit", "Thông tin học bổng HUIT", "xem_hoc_bong"),
    ("tai_khoan_cua_toi", "Tài khoản của tôi", None),
    ("sinh_vien", "Sinh viên", "xem_sinh_vien"),
    ("ho_so", "Hồ sơ học bổng", "xem_ho_so"),
    ("duyet_hoc_bong", "Xét duyệt học bổng", "xem_bao_cao"),
    ("hoc_bong", "Học bổng", "xem_hoc_bong"),
    ("phan_quyen", "Quản lý tài khoản", "quan_ly_tai_khoan"),
    ("bao_cao", "Báo cáo", "xem_bao_cao"),
)


class CuaSoChinh(tk.Tk):
    """Cửa sổ chính của hệ thống. Các trang được tạo sẵn và chuyển qua lại bằng tkraise()."""

    def __init__(self, ql=None, tai_khoan=None, ql_hb=None, xet=None, ql_tk=None):
        """
        Tất cả các trang dùng chung một bộ service và đối tượng tài khoản đã đăng nhập.
        Quyền được suy ra từ vai trò, không nhận cờ chỉnh sửa do giao diện tự quyết định.
        """
        super().__init__()
        self.title("Hệ thống quản lý học bổng")
        self.geometry("1040x760")
        self.minsize(960, 640)
        self.configure(bg=MAU_NEN)
        self.columnconfigure(1, weight=1)
        self.rowconfigure(0, weight=1)
        self.dang_xuat_requested = False
        self.protocol("WM_DELETE_WINDOW", self._dong_cua_so)

        self.ql = QuanLySinhVien() if ql is None else ql
        self.ql_hb = QuanLyHocBong() if ql_hb is None else ql_hb
        self.xet = XetDuyetHocBong(self.ql, self.ql_hb) if xet is None else xet
        self.ql_tk = ql_tk
        self.tai_khoan = tai_khoan
        self.duoc_chinh_sua = co_quyen(tai_khoan, "sua_sinh_vien")
        if self.tai_khoan is not None:
            self.ql.tai_khoan = tai_khoan
            self.ql.nguoi_dung = tai_khoan.ten_dang_nhap
        if self.ql_tk is not None:
            self.ql_tk.ql_sv = self.ql

        self._trang = {}
        self._nut_menu = {}
        self._cs_thong_ke = None
        self._khoa_hien_tai = None

        self._tao_thanh_ben()
        self._tao_vung_noi_dung()
        self._tao_cac_trang()
        self.chon_trang("tong_quan")

        self.bind("<F5>", lambda _e: self._tai_lai())
        self.bind("<Control-f>", self._tim_sinh_vien)

        try:
            self.state("zoomed")
        except tk.TclError:
            pass

    # ------------------------------------------------------------------
    # Thanh bên
    # ------------------------------------------------------------------
    def _tao_thanh_ben(self):
        thanh = tk.Frame(self, bg=MAU_HEADER, width=RONG_THANH_BEN)
        thanh.grid(row=0, column=0, sticky="ns")
        thanh.grid_propagate(False)
        thanh.columnconfigure(0, weight=1)

        tk.Label(thanh, text="QUẢN LÝ HỌC BỔNG", bg=MAU_HEADER, fg="#F8FAFC", font=FONT_TIEU_DE_THE,
                 anchor="w").grid(row=0, column=0, sticky="ew", padx=20, pady=(22, 2))
        tk.Label(thanh, text="Nhóm 08", bg=MAU_HEADER, fg=MAU_HEADER_PHU, font=FONT_NHO,
                 anchor="w").grid(row=1, column=0, sticky="ew", padx=20, pady=(0, 20))

        hang = 2
        for khoa, nhan, _quyen in DANH_MUC:
            if not self._duoc_mo(khoa):
                continue
            nut = tk.Button(
                thanh, text=nhan, anchor="w", font=FONT, bd=0, relief="flat", cursor="hand2",
                padx=20, pady=10, bg=MAU_HEADER, fg=MAU_MENU_CHU,
                activebackground="#1E293B", activeforeground="white",
                command=lambda k=khoa: self.chon_trang(k))
            nut.grid(row=hang, column=0, sticky="ew")
            self._nut_menu[khoa] = nut
            hang += 1

        hang_cuoi = hang
        thanh.rowconfigure(hang_cuoi, weight=1)
        if self.tai_khoan is None:
            thong_tin = "Chưa đăng nhập"
        else:
            thong_tin = f"{self.tai_khoan.ho_ten}\n{self.tai_khoan.nhan_vai_tro}"
        tk.Label(thanh, text=thong_tin, bg=MAU_HEADER, fg=MAU_HEADER_PHU, font=FONT_NHO,
                 anchor="w", justify="left").grid(row=hang_cuoi, column=0, sticky="sw", padx=20, pady=18)
        tk.Button(
            thanh,
            text="Đăng xuất",
            anchor="w",
            font=FONT,
            bd=0,
            relief="flat",
            cursor="hand2",
            padx=20,
            pady=10,
            bg=MAU_HEADER,
            fg=MAU_MENU_CHU,
            activebackground="#1E293B",
            activeforeground="white",
            command=self._dang_xuat,
        ).grid(row=hang_cuoi + 1, column=0, sticky="ew")

    def _dang_xuat(self):
        if not messagebox.askyesno(
            "Đăng xuất",
            "Bạn có muốn đăng xuất và quay lại màn hình đăng nhập không?",
            parent=self,
        ):
            return
        self.dang_xuat_requested = True
        self.destroy()

    def _dong_cua_so(self):
        """Đóng cửa sổ chính là thoát ứng dụng, không quay lại màn hình đăng nhập."""
        self.dang_xuat_requested = False
        self.destroy()

    # ------------------------------------------------------------------
    # Vùng nội dung và các trang
    # ------------------------------------------------------------------
    def _duoc_mo(self, khoa):
        quyen = next((q for k, _nhan, q in DANH_MUC if k == khoa), None)
        if quyen is None:
            return True
        if khoa == "phan_quyen" and self.ql_tk is None:
            return False
        if khoa == "tai_khoan_cua_toi" and self.ql_tk is None:
            return False
        return co_quyen(self.tai_khoan, quyen)

    def _tao_vung_noi_dung(self):
        self.vung = tk.Frame(self, bg=MAU_NEN)
        self.vung.grid(row=0, column=1, sticky="nsew", padx=KHOANG * 3, pady=KHOANG * 3)
        self.vung.columnconfigure(0, weight=1)
        self.vung.rowconfigure(0, weight=1)
        for khoa, _nhan, _quyen in DANH_MUC:
            if not self._duoc_mo(khoa):
                continue
            khung = tk.Frame(self.vung, bg=MAU_NEN)
            khung.grid(row=0, column=0, sticky="nsew")
            khung.columnconfigure(0, weight=1)
            khung.rowconfigure(0, weight=1)
            self._trang[khoa] = khung

    def _tao_cac_trang(self):
        self._xay_tong_quan(self._trang["tong_quan"])

        if "tai_khoan_cua_toi" in self._trang:
            self.tai_khoan_ca_nhan = TaiKhoanFrame(
                self._trang["tai_khoan_cua_toi"],
                self.ql_tk,
                self.tai_khoan,
            )
            self.tai_khoan_ca_nhan.grid(row=0, column=0, sticky="nsew")

        if "sinh_vien" in self._trang:
            self.sv = SinhVienFrame(
                self._trang["sinh_vien"],
                self.ql,
                kiem_tra_rang_buoc=self.xet.co_ho_so_sinh_vien,
                duoc_chinh_sua=self.duoc_chinh_sua,
            )
            self.sv.grid(row=0, column=0, sticky="nsew")

        if "ho_so" in self._trang:
            self.ho_so = HoSoFrame(
                self._trang["ho_so"], self.xet, self.ql_hb, self.ql, self.tai_khoan
            )
            self.ho_so.grid(row=0, column=0, sticky="nsew")

        if "duyet_hoc_bong" in self._trang:
            self.duyet_hoc_bong = DuyetHocBongFrame(
                self._trang["duyet_hoc_bong"],
                self.xet,
                self.ql_hb,
                self.ql,
                self.tai_khoan,
                mo_ho_so=lambda: self.chon_trang("ho_so"),
            )
            self.duyet_hoc_bong.grid(row=0, column=0, sticky="nsew")
        if "hoc_bong_huit" in self._trang:
            self.hoc_bong_huit = HocBongHUITFrame(
                self._trang["hoc_bong_huit"]
            )
            self.hoc_bong_huit.grid(
                row=0,
                column=0,
                sticky="nsew"
            )

        if "hoc_bong" in self._trang:
            self.hoc_bong = HocBongFrame(
                self._trang["hoc_bong"], self.ql_hb, self.xet, self.tai_khoan
            )
            self.hoc_bong.grid(row=0, column=0, sticky="nsew")

        if "phan_quyen" in self._trang:
            self.phan_quyen = PhanQuyenFrame(
                self._trang["phan_quyen"], self.ql_tk, self.tai_khoan
            )
            self.phan_quyen.grid(row=0, column=0, sticky="nsew")

        if "bao_cao" in self._trang:
            self.bao_cao = BaoCaoFrame(
                self._trang["bao_cao"], self.ql, self.ql_hb, self.xet, self.tai_khoan
            )
            self.bao_cao.grid(row=0, column=0, sticky="nsew")

    def chon_trang(self, khoa):
        """Hiện trang có khóa tương ứng và đổi màu nút trên thanh bên."""
        if khoa not in self._trang:
            messagebox.showwarning(
                "Không có quyền truy cập",
                "Vai trò hiện tại không được phép mở chức năng này.",
                parent=self,
            )
            return False
        self._trang[khoa].tkraise()
        self._khoa_hien_tai = khoa
        for k, nut in self._nut_menu.items():
            dang_chon = k == khoa
            nut.configure(bg=MAU_CHINH if dang_chon else MAU_HEADER,
                          fg="white" if dang_chon else MAU_MENU_CHU)
        if khoa == "tong_quan":
            self._lam_moi_tong_quan()
        else:
            self._lam_moi_trang(khoa)
        return True

    def _tai_lai(self):
        if self._khoa_hien_tai == "tong_quan":
            self.ql.tai_du_lieu()
            self._lam_moi_tong_quan()
        elif self._khoa_hien_tai:
            self._lam_moi_trang(self._khoa_hien_tai)

    def _lam_moi_trang(self, khoa):
        if khoa == "tai_khoan_cua_toi":
            self.tai_khoan_ca_nhan.lam_moi()
        elif khoa == "hoc_bong_huit":
            self.hoc_bong_huit.tai_du_lieu()
        elif khoa == "sinh_vien":
            self.sv.lam_moi_du_lieu()
        elif khoa == "ho_so":
            self.ho_so.lam_moi()
        elif khoa == "duyet_hoc_bong":
            self.duyet_hoc_bong.lam_moi()
        elif khoa == "hoc_bong":
            self.hoc_bong.lam_moi()
        elif khoa == "phan_quyen":
            self.phan_quyen.lam_moi()
        elif khoa == "bao_cao":
            self.bao_cao.lam_moi()

    def _tim_sinh_vien(self, _event=None):
        if "sinh_vien" not in self._trang:
            return
        self.chon_trang("sinh_vien")
        self.sv.o_tu_khoa.focus_set()

    # ----- Trang Tổng quan -----
    def _xay_tong_quan(self, khung):
        the = tao_the(khung)
        the.grid(row=0, column=0, sticky="nsew")
        the.columnconfigure(0, weight=1)
        noi = tk.Frame(the, bg=MAU_THE)
        noi.grid(row=0, column=0, sticky="nsew", padx=32, pady=28)
        noi.columnconfigure(0, weight=1)

        ten_hien_thi = self.tai_khoan.ho_ten if self.tai_khoan is not None else "bạn"
        tk.Label(noi, text=f"Chào mừng {ten_hien_thi}", bg=MAU_THE, fg=MAU_CHU, font=FONT_TIEU_DE,
                 anchor="w").grid(row=0, column=0, sticky="ew")
        self.var_tong_quan = tk.StringVar()
        tk.Label(noi, textvariable=self.var_tong_quan, bg=MAU_THE, fg=MAU_CHINH, font=FONT_DAM_NHO,
                 anchor="w", justify="left", wraplength=640).grid(row=1, column=0, sticky="ew", pady=(8, 4))
        la_sinh_vien = (
            self.tai_khoan is not None and self.tai_khoan.vai_tro == SINH_VIEN
        )
        if la_sinh_vien:
            tk.Label(
                noi,
                text="Điểm bên dưới chỉ thuộc hồ sơ của bạn; ứng dụng chưa lưu lịch sử điểm theo thời gian.",
                bg=MAU_THE,
                fg=MAU_CHU_PHU,
                font=FONT,
                anchor="w",
                justify="left",
                wraplength=640,
            ).grid(row=2, column=0, sticky="ew", pady=(0, 12))
            self._tao_bieu_do_diem_ca_nhan(noi)
        else:
            tk.Label(noi, text="Chọn chức năng ở thanh bên trái. Danh mục hiển thị theo quyền của tài khoản.",
                     bg=MAU_THE, fg=MAU_CHU_PHU, font=FONT, anchor="w", justify="left",
                     wraplength=640).grid(row=2, column=0, sticky="ew", pady=(0, 20))

        hang_nut = tk.Frame(noi, bg=MAU_THE)
        hang_nut.grid(row=4 if la_sinh_vien else 3, column=0, sticky="w")
        nut_hien = 0
        for khoa, nhan, _quyen in DANH_MUC:
            if khoa in self._trang and khoa != "tong_quan":
                ttk.Button(
                    hang_nut,
                    text=f"Mở {nhan.lower()}",
                    style="Chinh.TButton" if nut_hien == 0 else "TButton",
                    command=lambda k=khoa: self.chon_trang(k),
                ).grid(row=0, column=nut_hien, padx=(0, KHOANG))
                nut_hien += 1

    def _tao_bieu_do_diem_ca_nhan(self, noi):
        """Biểu đồ GPA và điểm rèn luyện của riêng sinh viên đang đăng nhập."""
        the = tk.Frame(noi, bg=MAU_THE)
        the.grid(row=3, column=0, sticky="ew", pady=(0, 20))
        the.columnconfigure(0, weight=1)
        the.columnconfigure(1, weight=1)

        self.var_gpa_ca_nhan = tk.StringVar(value="—")
        self.var_gpa_xep_loai = tk.StringVar(value="")
        self.var_drl_ca_nhan = tk.StringVar(value="—")
        self.var_drl_xep_loai = tk.StringVar(value="")

        cac_diem = (
            (
                "GPA tích lũy",
                "Thang 4.0",
                self.var_gpa_ca_nhan,
                self.var_gpa_xep_loai,
                4.0,
            ),
            (
                "Điểm rèn luyện",
                "Thang 100",
                self.var_drl_ca_nhan,
                self.var_drl_xep_loai,
                100.0,
            ),
        )
        self._dong_do_diem = {}
        for cot, (ten, thang, var_gia_tri, var_xep_loai, toi_da) in enumerate(cac_diem):
            khung = tk.Frame(the, bg=MAU_NEN, padx=18, pady=16)
            khung.grid(row=0, column=cot, sticky="nsew", padx=(0 if cot == 0 else KHOANG, 0))
            tk.Label(
                khung, text=ten, bg=MAU_NEN, fg=MAU_CHU, font=FONT_DAM_NHO, anchor="w"
            ).grid(row=0, column=0, sticky="ew")
            tk.Label(
                khung, text=thang, bg=MAU_NEN, fg=MAU_CHU_PHU, font=FONT_NHO, anchor="w"
            ).grid(row=1, column=0, sticky="ew", pady=(2, 4))
            tk.Label(
                khung, textvariable=var_gia_tri, bg=MAU_NEN, fg=MAU_CHINH,
                font=FONT_SO_LON, anchor="w"
            ).grid(row=2, column=0, sticky="ew")
            meter = ScoreMeter(
                khung, toi_da=toi_da, nen=MAU_NEN, width=320, height=22
            )
            meter.grid(row=3, column=0, sticky="ew", pady=(6, 4))
            tk.Label(
                khung, textvariable=var_xep_loai, bg=MAU_NEN, fg=MAU_CHU_PHU,
                font=FONT_NHO, anchor="w"
            ).grid(row=4, column=0, sticky="ew")
            khung.columnconfigure(0, weight=1)
            self._dong_do_diem[ten] = meter

    def _lam_moi_tong_quan(self):
        if self.tai_khoan is not None and self.tai_khoan.vai_tro == SINH_VIEN:
            sv = self.ql.lay_theo_ma(self.tai_khoan.ma_sv)
            if sv is None:
                self.var_tong_quan.set("Chưa tìm thấy hồ sơ điểm của bạn trong danh sách sinh viên.")
                self.var_gpa_ca_nhan.set("—")
                self.var_gpa_xep_loai.set("")
                self.var_drl_ca_nhan.set("—")
                self.var_drl_xep_loai.set("")
                self._dong_do_diem["GPA tích lũy"].dat_gia_tri(None)
                self._dong_do_diem["Điểm rèn luyện"].dat_gia_tri(None)
                return
            self.var_tong_quan.set(f"Mã SV: {sv.ma_sv}   •   Lớp: {sv.lop}")
            self.var_gpa_ca_nhan.set(f"{sv.gpa:.2f} / 4.00")
            self.var_gpa_xep_loai.set(f"Xếp loại học lực: {sv.xep_loai_hoc_luc()}")
            self.var_drl_ca_nhan.set(f"{sv.diem_ren_luyen:.1f} / 100")
            self.var_drl_xep_loai.set(f"Xếp loại rèn luyện: {sv.xep_loai_ren_luyen()}")
            self._dong_do_diem["GPA tích lũy"].dat_gia_tri(sv.gpa)
            self._dong_do_diem["Điểm rèn luyện"].dat_gia_tri(sv.diem_ren_luyen)
            return

        if not co_quyen(self.tai_khoan, "xem_sinh_vien"):
            if self.tai_khoan is not None and self.tai_khoan.vai_tro == SINH_VIEN:
                self.var_tong_quan.set(
                    "Bạn có thể xem học bổng đang mở, nộp hồ sơ và theo dõi kết quả xét duyệt."
                )
            else:
                self.var_tong_quan.set(
                    f"Đã đăng nhập với vai trò {self.tai_khoan.nhan_vai_tro if self.tai_khoan else 'chỉ xem'}."
                )
            return
        ds = self.ql.danh_sach()
        if not ds:
            self.var_tong_quan.set("Chưa có sinh viên nào.")
            return
        s = tong_quan(ds)
        self.var_tong_quan.set(f"Hiện có {s['tong']} sinh viên thuộc {s['so_lop']} lớp.   "
                               f"GPA trung bình: {s['gpa_tb']:.2f}")

    def mo_thong_ke(self):
        if not co_quyen(self.tai_khoan, "xem_bao_cao"):
            messagebox.showwarning("Không có quyền", "Bạn không có quyền xem báo cáo.", parent=self)
            return
        if self._cs_thong_ke is not None and self._cs_thong_ke.winfo_exists():
            self._cs_thong_ke.lam_moi()
            self._cs_thong_ke.lift()
            return
        self._cs_thong_ke = CuaSoThongKe(self, self.ql)

    # ------------------------------------------------------------------
    def report_callback_exception(self, exc, val, tb):
        messagebox.showerror("Đã xảy ra lỗi", f"{val}\n\nỨng dụng vẫn tiếp tục chạy.", parent=self)


def main():
    try:
        # Dùng chung các service giữa trang giao diện và đăng nhập.
        ql = QuanLySinhVien()
        ql_hb = QuanLyHocBong()
        xet = XetDuyetHocBong(ql, ql_hb)
        ql_tk = QuanLyTaiKhoan(ql_sv=ql)
        while True:
            tai_khoan = dang_nhap(ql_tk)
            if tai_khoan is None:
                return

            ql.tai_khoan = tai_khoan
            ql.nguoi_dung = tai_khoan.ten_dang_nhap
            cua_so = CuaSoChinh(
                ql=ql,
                tai_khoan=tai_khoan,
                ql_hb=ql_hb,
                xet=xet,
                ql_tk=ql_tk,
            )
            cua_so.mainloop()
            if not cua_so.dang_xuat_requested:
                return

            # Màn hình đăng nhập và kích hoạt cần đọc được danh sách trước khi có user mới.
            ql.tai_khoan = None
            ql.nguoi_dung = "system"

    except (LoiFileError, ValueError, KeyError) as e:
        goc = tk.Tk()
        goc.withdraw()
        messagebox.showerror(
            "Không khởi động được ứng dụng",
            f"{e}\n\nỨng dụng sẽ đóng để tránh ghi đè dữ liệu."
        )
        goc.destroy()
if __name__ == "__main__":
    main()