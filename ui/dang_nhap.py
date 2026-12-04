"""Module ui/dang_nhap.py - màn hình đăng nhập.

Dùng: tai_khoan = dang_nhap(ql_tk)  -> TaiKhoan hoặc None nếu người dùng đóng cửa sổ.
"""

import tkinter as tk
from tkinter import messagebox, ttk

from services.luu_tru_json import LoiFileError
from ui.theme import FONT, FONT_NHO, FONT_TIEU_DE, MAU_CANH_BAO, MAU_CHU_PHU, MAU_HEADER, MAU_NEN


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
        self.geometry("400x500" if self.lan_dau else "400x470")
        self.resizable(False, False)
        self.configure(bg=MAU_NEN)

        dau = tk.Frame(self, bg=MAU_HEADER)
        dau.pack(fill="x")
        tk.Label(dau, text="QUẢN LÝ HỌC BỔNG", bg=MAU_HEADER, fg="#F8FAFC",
                 font=FONT_TIEU_DE).pack(pady=(22, 2))
        mo_ta = "Tạo mật khẩu cho quản trị viên đầu tiên" if self.lan_dau else "Đăng nhập để tiếp tục"
        tk.Label(dau, text=mo_ta, bg=MAU_HEADER, fg="#CBD5E1",
                 font=FONT_NHO).pack(pady=(0, 18))

        than = tk.Frame(self, bg=MAU_NEN)
        than.pack(fill="both", expand=True, padx=32, pady=20)
        than.columnconfigure(0, weight=1)

        self.var_ten = tk.StringVar(value="admin" if self.lan_dau else "")
        self.var_mk = tk.StringVar()
        self.var_mk_xac_nhan = tk.StringVar()
        tk.Label(than, text="Tên đăng nhập", bg=MAU_NEN, font=FONT, anchor="w").grid(
            row=0, column=0, sticky="ew")
        self.o_ten = ttk.Entry(
            than,
            textvariable=self.var_ten,
            font=FONT,
            state="readonly" if self.lan_dau else "normal",
        )
        self.o_ten.grid(row=1, column=0, sticky="ew", pady=(2, 12))
        hang_mk = 3
        if self.lan_dau:
            tk.Label(
                than,
                text="Mật khẩu mới (ít nhất 6 ký tự)",
                bg=MAU_NEN,
                font=FONT,
                anchor="w",
            ).grid(row=2, column=0, sticky="ew")
        else:
            tk.Label(than, text="Mật khẩu", bg=MAU_NEN, font=FONT, anchor="w").grid(
                row=2, column=0, sticky="ew"
            )
        self.o_mk = ttk.Entry(than, textvariable=self.var_mk, font=FONT, show="•")
        self.o_mk.grid(row=hang_mk, column=0, sticky="ew", pady=(2, 8))

        hang_loi = 4
        if self.lan_dau:
            tk.Label(than, text="Nhập lại mật khẩu", bg=MAU_NEN, font=FONT, anchor="w").grid(
                row=4, column=0, sticky="ew"
            )
            self.o_mk_xac_nhan = ttk.Entry(
                than, textvariable=self.var_mk_xac_nhan, font=FONT, show="•"
            )
            self.o_mk_xac_nhan.grid(row=5, column=0, sticky="ew", pady=(2, 8))
            hang_loi = 6
        self.var_loi = tk.StringVar()
        tk.Label(than, textvariable=self.var_loi, bg=MAU_NEN, fg=MAU_CANH_BAO, font=FONT_NHO,
                 wraplength=300, justify="left", anchor="w").grid(
                     row=hang_loi, column=0, sticky="ew"
                 )
        ttk.Button(
            than,
            text="Tạo tài khoản quản trị" if self.lan_dau else "Đăng nhập",
            style="Chinh.TButton",
            command=self._dang_nhap,
        ).grid(row=hang_loi + 1, column=0, sticky="ew", pady=(8, 0))
        if not self.lan_dau:
            ttk.Button(
                than,
                text="Sinh viên đăng ký bằng mã kích hoạt",
                command=self._mo_dang_ky,
            ).grid(row=hang_loi + 2, column=0, sticky="ew", pady=(6, 0))

        self.bind("<Return>", lambda _e: self._dang_nhap())
        (self.o_mk if self.lan_dau else self.o_ten).focus_set()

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
        self.geometry("430x510")
        self.resizable(False, False)
        self.configure(bg=MAU_NEN)
        self.transient(master)
        self.grab_set()

        than = tk.Frame(self, bg=MAU_NEN)
        than.pack(fill="both", expand=True, padx=30, pady=24)
        than.columnconfigure(0, weight=1)
        tk.Label(
            than,
            text="ĐĂNG KÝ TÀI KHOẢN SINH VIÊN",
            bg=MAU_NEN,
            fg=MAU_HEADER,
            font=FONT_TIEU_DE,
        ).grid(row=0, column=0, sticky="w")
        tk.Label(
            than,
            text="Nhập mã kích hoạt gốc 16 ký tự trong file CSV được cấp riêng. "
                 "Không nhập mã băm; chỉ mã sinh viên thì chưa đủ để đăng ký.",
            bg=MAU_NEN,
            fg=MAU_CHU_PHU,
            font=FONT_NHO,
            wraplength=360,
            justify="left",
        ).grid(row=1, column=0, sticky="w", pady=(5, 16))

        self.var_ma_sv = tk.StringVar()
        self.var_ma_kich_hoat = tk.StringVar()
        self.var_ten_dang_nhap = tk.StringVar()
        self.var_mat_khau = tk.StringVar()
        self.var_xac_nhan = tk.StringVar()
        cac_truong = (
            ("Mã sinh viên", self.var_ma_sv, ""),
            ("Mã kích hoạt", self.var_ma_kich_hoat, ""),
            ("Tên đăng nhập (chữ thường, số, _ hoặc .)", self.var_ten_dang_nhap, ""),
            ("Mật khẩu mới (ít nhất 6 ký tự)", self.var_mat_khau, "•"),
            ("Nhập lại mật khẩu", self.var_xac_nhan, "•"),
        )
        self.o_ma = None
        for hang, (nhan, bien, an) in enumerate(cac_truong, start=1):
            tk.Label(
                than, text=nhan, bg=MAU_NEN, font=FONT, anchor="w"
            ).grid(row=hang * 2, column=0, sticky="ew")
            o_nhap = ttk.Entry(than, textvariable=bien, font=FONT, show=an)
            o_nhap.grid(row=hang * 2 + 1, column=0, sticky="ew", pady=(2, 8))
            if hang == 1:
                self.o_ma = o_nhap

        self.var_loi = tk.StringVar()
        tk.Label(
            than,
            textvariable=self.var_loi,
            bg=MAU_NEN,
            fg=MAU_CANH_BAO,
            font=FONT_NHO,
            wraplength=360,
            justify="left",
            anchor="w",
        ).grid(row=12, column=0, sticky="ew", pady=(0, 4))
        ttk.Button(
            than,
            text="Tạo tài khoản",
            style="Chinh.TButton",
            command=self._kich_hoat,
        ).grid(row=13, column=0, sticky="ew")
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