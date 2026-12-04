"""Trang thông tin tài khoản cá nhân và đổi mật khẩu."""

import tkinter as tk
from tkinter import messagebox, ttk

from ui.style_chung import cai_dat_style
from ui.theme import (
    FONT_DAM_NHO,
    FONT_NHO,
    FONT_TIEU_DE,
    KHOANG,
    MAU_CHU,
    MAU_CHU_PHU,
    MAU_NEN,
    MAU_THE,
    tao_the,
)
from ui.tien_ich import thuc_hien


class TaiKhoanFrame(tk.Frame):
    """Cho người dùng xem tên đăng nhập và tự đổi mật khẩu của chính mình."""

    def __init__(self, master, ql_tk, tai_khoan):
        super().__init__(master, bg=MAU_NEN)
        cai_dat_style(self)
        self.ql_tk = ql_tk
        self.tai_khoan = tai_khoan
        self._tao_giao_dien()
        self.lam_moi()

    def _tao_giao_dien(self):
        self.columnconfigure(0, weight=1)
        self.rowconfigure(1, weight=1)
        tk.Label(
            self,
            text="Tài khoản của tôi",
            bg=MAU_NEN,
            fg=MAU_CHU,
            font=FONT_TIEU_DE,
            anchor="w",
        ).grid(row=0, column=0, sticky="w", pady=(0, KHOANG))

        khung = tao_the(self)
        khung.grid(row=1, column=0, sticky="nsew")
        noi = tk.Frame(khung, bg=MAU_THE)
        noi.grid(row=0, column=0, sticky="nsew", padx=24, pady=22)
        noi.columnconfigure(0, weight=1)
        noi.columnconfigure(1, weight=1)

        tk.Label(
            noi,
            text="THÔNG TIN ĐĂNG NHẬP",
            bg=MAU_THE,
            fg=MAU_CHU,
            font=FONT_DAM_NHO,
            anchor="w",
        ).grid(row=0, column=0, columnspan=2, sticky="ew", pady=(0, 14))

        self.var_ten_dang_nhap = tk.StringVar()
        self.var_vai_tro = tk.StringVar()
        self.var_ma_sv = tk.StringVar()
        self._nhan_ma_sv = tk.Label(
            noi, text="Mã sinh viên", bg=MAU_THE, fg=MAU_CHU_PHU, font=FONT_NHO
        )
        self._o_ma_sv = ttk.Entry(noi, textvariable=self.var_ma_sv, state="readonly")

        for hang, (nhan, bien) in enumerate((
            ("Tên đăng nhập", self.var_ten_dang_nhap),
            ("Vai trò", self.var_vai_tro),
        ), start=1):
            tk.Label(
                noi, text=nhan, bg=MAU_THE, fg=MAU_CHU_PHU, font=FONT_NHO, anchor="w"
            ).grid(row=hang, column=0, sticky="w", padx=(0, KHOANG), pady=4)
            ttk.Entry(noi, textvariable=bien, state="readonly").grid(
                row=hang, column=1, sticky="ew", pady=4
            )

        tk.Label(
            noi,
            text="ĐỔI MẬT KHẨU",
            bg=MAU_THE,
            fg=MAU_CHU,
            font=FONT_DAM_NHO,
            anchor="w",
        ).grid(row=4, column=0, columnspan=2, sticky="ew", pady=(24, 10))

        self.var_mat_khau_cu = tk.StringVar()
        self.var_mat_khau_moi = tk.StringVar()
        self.var_xac_nhan = tk.StringVar()
        for hang, (nhan, bien) in enumerate((
            ("Mật khẩu hiện tại", self.var_mat_khau_cu),
            ("Mật khẩu mới (ít nhất 6 ký tự)", self.var_mat_khau_moi),
            ("Nhập lại mật khẩu mới", self.var_xac_nhan),
        ), start=5):
            tk.Label(
                noi, text=nhan, bg=MAU_THE, fg=MAU_CHU_PHU, font=FONT_NHO, anchor="w"
            ).grid(row=hang, column=0, sticky="w", padx=(0, KHOANG), pady=4)
            ttk.Entry(noi, textvariable=bien, show="*").grid(
                row=hang, column=1, sticky="ew", pady=4
            )

        self.var_loi = tk.StringVar()
        tk.Label(
            noi,
            textvariable=self.var_loi,
            bg=MAU_THE,
            fg=MAU_CHU_PHU,
            font=FONT_NHO,
            anchor="w",
        ).grid(row=8, column=0, columnspan=2, sticky="ew", pady=(4, 0))
        ttk.Button(
            noi,
            text="Cập nhật mật khẩu",
            style="Chinh.TButton",
            command=self.doi_mat_khau,
        ).grid(row=9, column=1, sticky="e", pady=(KHOANG, 0))

    def lam_moi(self):
        self.var_ten_dang_nhap.set(self.tai_khoan.ten_dang_nhap)
        self.var_vai_tro.set(self.tai_khoan.nhan_vai_tro)
        if self.tai_khoan.ma_sv:
            self.var_ma_sv.set(self.tai_khoan.ma_sv)
            self._nhan_ma_sv.grid(row=3, column=0, sticky="w", padx=(0, KHOANG), pady=4)
            self._o_ma_sv.grid(row=3, column=1, sticky="ew", pady=4)

    def doi_mat_khau(self):
        if self.var_mat_khau_moi.get() != self.var_xac_nhan.get():
            self.var_loi.set("Hai lần nhập mật khẩu mới chưa khớp.")
            self.var_xac_nhan.set("")
            return
        ok, _ = thuc_hien(
            self,
            self.ql_tk.doi_mat_khau,
            self.tai_khoan,
            self.var_mat_khau_cu.get(),
            self.var_mat_khau_moi.get(),
        )
        if not ok:
            return
        self.var_mat_khau_cu.set("")
        self.var_mat_khau_moi.set("")
        self.var_xac_nhan.set("")
        self.var_loi.set("Mật khẩu đã được cập nhật.")
        messagebox.showinfo(
            "Đổi mật khẩu thành công",
            "Hãy dùng mật khẩu mới ở lần đăng nhập tiếp theo.",
            parent=self,
        )
