"""Module ui/dang_nhap.py - màn hình đăng nhập và đăng ký (giao diện pastel dễ thương).

Dùng: tai_khoan = dang_nhap(ql_tk)  -> TaiKhoan hoặc None nếu người dùng đóng cửa sổ.
Bố cục: bên trái là bảng giới thiệu Nhóm 08, bên phải là biểu mẫu.
"""

import tkinter as tk
from tkinter import messagebox

from services.luu_tru_json import LoiFileError
from ui.theme import (FONT, FONT_HO, FONT_NHO, MAU_CANH_BAO, MAU_CHINH, MAU_CHU, MAU_CHU_PHU,
                      MAU_HONG, MAU_HONG_NHAT, MAU_NEN, MAU_THE, MAU_TIM_NHAT)
from ui.thanh_phan_dep import (LOP, TEN_NHOM, THANH_VIEN, NutBo, OBo, can_giua, hcn_bo_tron,
                               tron_mau, ve_bang_nhom, ve_gradient, ve_logo, ve_ngoi_sao)

MAU_TREN = "#8E63F2"
MAU_DUOI = "#F58FC0"
RONG_TRAI = 400


def _trang_tri(canvas, rong, cao):
    """Vòng tròn, ngôi sao mờ làm nền cho bảng bên trái."""
    for cx, cy, r, t in ((rong - 40, 40, 90, 0.18), (30, cao - 90, 120, 0.14), (rong - 20, cao - 160, 60, 0.2)):
        mau = tron_mau(canvas.itemcget("nen", "fill") if False else MAU_TREN, "#FFFFFF", t)
        canvas.create_oval(cx - r, cy - r, cx + r, cy + r, fill=mau, outline="")
    for x, y, r in ((340, 150, 9), (360, 255, 5), (300, 60, 6)):
        ve_ngoi_sao(canvas, x, y, r, "#FFF3FA")


class CuaSoDangNhap(tk.Tk):
    def __init__(self, ql_tk):
        super().__init__()
        self.ql_tk = ql_tk
        self.tai_khoan = None
        self.lan_dau = ql_tk.can_khoi_tao_admin
        self.title(
            "Khởi tạo quản trị - Hệ thống quản lý học bổng"
            if self.lan_dau
            else "Đăng nhập - Hệ thống quản lý học bổng"
        )
        self.cao = 600 if self.lan_dau else 580
        self.rong = 880
        can_giua(self, self.rong, self.cao)
        self.resizable(False, False)
        self.configure(bg=MAU_THE)

        self._tao_ben_trai()
        self._tao_ben_phai()

        self.bind("<Return>", lambda _e: self._dang_nhap())
        (self.o_mk if self.lan_dau else self.o_ten).focus_set()

    # ---- Bên trái: giới thiệu nhóm ----
    def _tao_ben_trai(self):
        cv = tk.Canvas(self, width=RONG_TRAI, height=self.cao, highlightthickness=0, bd=0)
        cv.pack(side="left", fill="y")
        ve_gradient(cv, RONG_TRAI, self.cao, MAU_TREN, MAU_DUOI)
        _trang_tri(cv, RONG_TRAI, self.cao)
        ve_logo(cv, 70, 78, 30)
        cv.create_text(112, 66, text="HUIT", anchor="w", fill="white", font=(FONT_HO, 10, "bold"))
        cv.create_text(112, 86, text=f"{TEN_NHOM} • {LOP}", anchor="w", fill="#FFEAF5", font=(FONT_HO, 9))
        cv.create_text(36, 150, text="Hệ thống\nQuản lý Học bổng", anchor="nw", fill="white",
                       font=(FONT_HO, 22, "bold"), justify="left")
        cv.create_text(36, 240, text="Theo dõi hồ sơ, xét duyệt và thống kê\nhọc bổng sinh viên thật dễ dàng.",
                       anchor="nw", fill="#FFF0F8", font=(FONT_HO, 10), justify="left")
        ve_bang_nhom(cv, 28, 292, RONG_TRAI - 56, "#FFFFFF", MAU_CHU, MAU_CHU_PHU)
        cv.create_text(RONG_TRAI / 2, self.cao - 22, text="Bài tập lớn Python  •  Lập trình hướng đối tượng",
                       fill="#FFF0F8", font=(FONT_HO, 8))

    # ---- Bên phải: biểu mẫu ----
    def _tao_ben_phai(self):
        phai = tk.Frame(self, bg=MAU_THE)
        phai.pack(side="left", fill="both", expand=True)
        than = tk.Frame(phai, bg=MAU_THE)
        than.pack(fill="both", expand=True, padx=52, pady=(46, 24))
        than.columnconfigure(0, weight=1)

        hcn = tk.Label(than, text=" KHỞI TẠO LẦN ĐẦU " if self.lan_dau else " CHÀO MỪNG TRỞ LẠI ",
                       bg=MAU_HONG_NHAT, fg="#D6366F", font=(FONT_HO, 8, "bold"), padx=6, pady=3)
        hcn.grid(row=0, column=0, sticky="w")
        tk.Label(than, text="Tạo tài khoản quản trị" if self.lan_dau else "Đăng nhập",
                 bg=MAU_THE, fg=MAU_CHU, font=(FONT_HO, 22, "bold"), anchor="w").grid(
                     row=1, column=0, sticky="ew", pady=(10, 0))
        mo_ta = ("Đặt mật khẩu cho quản trị viên đầu tiên" if self.lan_dau
                 else "Nhập tài khoản để vào hệ thống quản lý học bổng")
        tk.Label(than, text=mo_ta, bg=MAU_THE, fg=MAU_CHU_PHU, font=FONT, anchor="w").grid(
            row=2, column=0, sticky="ew", pady=(2, 22))

        self.var_ten = tk.StringVar(value="admin" if self.lan_dau else "")
        self.var_mk = tk.StringVar()
        self.var_mk_xac_nhan = tk.StringVar()

        o = OBo(than, "TÊN ĐĂNG NHẬP", self.var_ten, chi_doc=self.lan_dau)
        o.grid(row=3, column=0, sticky="ew", pady=(0, 14))
        self.o_ten = o.entry
        o = OBo(than, "MẬT KHẨU MỚI (ÍT NHẤT 6 KÝ TỰ)" if self.lan_dau else "MẬT KHẨU", self.var_mk, an=True)
        o.grid(row=4, column=0, sticky="ew", pady=(0, 14))
        self.o_mk = o.entry
        hang_loi = 5
        if self.lan_dau:
            o = OBo(than, "NHẬP LẠI MẬT KHẨU", self.var_mk_xac_nhan, an=True)
            o.grid(row=5, column=0, sticky="ew", pady=(0, 14))
            self.o_mk_xac_nhan = o.entry
            hang_loi = 6

        self.var_loi = tk.StringVar()
        tk.Label(than, textvariable=self.var_loi, bg=MAU_THE, fg=MAU_CANH_BAO, font=FONT_NHO,
                 wraplength=330, justify="left", anchor="w").grid(row=hang_loi, column=0, sticky="ew")
        NutBo(than, "Tạo tài khoản quản trị" if self.lan_dau else "Đăng nhập",
              command=self._dang_nhap).grid(row=hang_loi + 1, column=0, sticky="ew", pady=(6, 0))
        if not self.lan_dau:
            tk.Label(than, text="Bạn là sinh viên mới?", bg=MAU_THE, fg=MAU_CHU_PHU, font=FONT_NHO).grid(
                row=hang_loi + 2, column=0, pady=(20, 6))
            NutBo(than, "Đăng ký bằng mã kích hoạt", command=self._mo_dang_ky, bg=MAU_TIM_NHAT,
                  bg_hover="#E6DAFF", fg=MAU_CHINH).grid(row=hang_loi + 3, column=0, sticky="ew")

        tk.Label(than, text=f"© {TEN_NHOM} – Lớp {LOP}", bg=MAU_THE, fg="#B3A9CC", font=(FONT_HO, 8)).grid(
            row=hang_loi + 4, column=0, sticky="s", pady=(18, 0))
        than.rowconfigure(hang_loi + 4, weight=1)

    def _mo_dang_ky(self):
        CuaSoKichHoat(self, self.ql_tk)

    def _dang_nhap(self):
        try:
            if self.lan_dau:
                mat_khau = self.var_mk.get()
                if mat_khau != self.var_mk_xac_nhan.get():
                    raise ValueError("Hai lần nhập mật khẩu chưa khớp.")
                self.ql_tk.khoi_tao_quan_tri(mat_khau)
                self.tai_khoan = self.ql_tk.dang_nhap("admin", mat_khau)
            else:
                self.tai_khoan = self.ql_tk.dang_nhap(self.var_ten.get(), self.var_mk.get())
        except ValueError as e:
            self.var_loi.set(str(e))
            self.var_mk.set("")
            if self.lan_dau:
                self.var_mk_xac_nhan.set("")
            self.o_mk.focus_set()
            return
        self.destroy()


class CuaSoKichHoat(tk.Toplevel):
    """Biểu mẫu sinh viên tự đặt thông tin đăng nhập bằng mã đã được phân phối."""

    def __init__(self, master, ql_tk):
        super().__init__(master)
        self.ql_tk = ql_tk
        self.title("Đăng ký tài khoản sinh viên")
        rong, cao = 480, 760
        self.resizable(False, False)
        self.configure(bg=MAU_THE)
        self.transient(master)
        can_giua(self, rong, cao)
        self.grab_set()

        # Banner gradient
        cv = tk.Canvas(self, width=rong, height=128, highlightthickness=0, bd=0)
        cv.pack(fill="x")
        ve_gradient(cv, rong, 128, MAU_TREN, MAU_DUOI)
        for cx, cy, r, t in ((rong - 30, 20, 70, 0.18), (20, 120, 60, 0.14)):
            cv.create_oval(cx - r, cy - r, cx + r, cy + r, fill=tron_mau(MAU_TREN, "#FFFFFF", t), outline="")
        ve_ngoi_sao(cv, rong - 120, 40, 8, "#FFF3FA")
        ve_ngoi_sao(cv, 250, 100, 5, "#FFF3FA")
        ve_logo(cv, 62, 64, 28)
        cv.create_text(104, 50, text="Đăng ký sinh viên", anchor="w", fill="white", font=(FONT_HO, 17, "bold"))
        cv.create_text(104, 76, text=f"Hệ thống quản lý học bổng  •  {TEN_NHOM}", anchor="w",
                       fill="#FFEAF5", font=(FONT_HO, 9))

        than = tk.Frame(self, bg=MAU_THE)
        than.pack(fill="both", expand=True, padx=38, pady=(18, 12))
        than.columnconfigure(0, weight=1)
        tk.Label(than, text="Nhập mã kích hoạt gốc 16 ký tự trong file CSV được cấp riêng. "
                            "Không nhập mã băm; chỉ mã sinh viên thì chưa đủ để đăng ký.",
                 bg=MAU_HONG_NHAT, fg="#B03A67", font=FONT_NHO, wraplength=370, justify="left",
                 padx=12, pady=8).grid(row=0, column=0, sticky="ew", pady=(0, 14))

        self.var_ma_sv = tk.StringVar()
        self.var_ma_kich_hoat = tk.StringVar()
        self.var_ten_dang_nhap = tk.StringVar()
        self.var_mat_khau = tk.StringVar()
        self.var_xac_nhan = tk.StringVar()
        cac_truong = (
            ("MÃ SINH VIÊN", self.var_ma_sv, False),
            ("MÃ KÍCH HOẠT", self.var_ma_kich_hoat, False),
            ("TÊN ĐĂNG NHẬP (CHỮ THƯỜNG, SỐ, _ HOẶC .)", self.var_ten_dang_nhap, False),
            ("MẬT KHẨU MỚI (ÍT NHẤT 6 KÝ TỰ)", self.var_mat_khau, True),
            ("NHẬP LẠI MẬT KHẨU", self.var_xac_nhan, True),
        )
        self.o_ma = None
        for hang, (nhan, bien, an) in enumerate(cac_truong, start=1):
            o = OBo(than, nhan, bien, an=an)
            o.grid(row=hang, column=0, sticky="ew", pady=(0, 10))
            if hang == 1:
                self.o_ma = o

        self.var_loi = tk.StringVar()
        tk.Label(than, textvariable=self.var_loi, bg=MAU_THE, fg=MAU_CANH_BAO, font=FONT_NHO,
                 wraplength=370, justify="left", anchor="w").grid(row=12, column=0, sticky="ew", pady=(0, 4))
        NutBo(than, "Tạo tài khoản", command=self._kich_hoat).grid(row=13, column=0, sticky="ew")
        tk.Label(than, text=f"{TEN_NHOM} – Lớp {LOP}  •  " + ", ".join(t[0].split()[-1] for t in THANH_VIEN),
                 bg=MAU_THE, fg="#B3A9CC", font=(FONT_HO, 8)).grid(row=14, column=0, pady=(14, 0))
        self.bind("<Return>", self._enter_to_activate)
        self.o_ma.focus_set()

    def _enter_to_activate(self, _event=None):
        self._kich_hoat()
        return "break"

    def _kich_hoat(self):
        if self.var_mat_khau.get() != self.var_xac_nhan.get():
            self.var_loi.set("Hai lần nhập mật khẩu chưa khớp.")
            self.var_xac_nhan.set("")
            return
        try:
            tk_obj = self.ql_tk.kich_hoat_tai_khoan(
                self.var_ma_sv.get(),
                self.var_ma_kich_hoat.get(),
                self.var_ten_dang_nhap.get(),
                self.var_mat_khau.get(),
            )
        except (ValueError, PermissionError, LoiFileError) as e:
            self.var_loi.set(str(e))
            self.var_ma_kich_hoat.set("")
            self.var_mat_khau.set("")
            self.var_xac_nhan.set("")
            return

        self.master.var_ten.set(tk_obj.ten_dang_nhap)
        messagebox.showinfo(
            "Đăng ký thành công",
            "Tài khoản đã được tạo. Bạn có thể đăng nhập bằng tên đăng nhập và mật khẩu vừa đặt.",
            parent=self,
        )
        self.destroy()


def dang_nhap(ql_tk):
    cua_so = CuaSoDangNhap(ql_tk)
    cua_so.mainloop()
    return cua_so.tai_khoan
