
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
)
from ui.tien_ich import thuc_hien


class TaiKhoanFrame(tk.Frame):
    """Cho người dùng xem thông tin và đổi mật khẩu cá nhân."""

    XANH = "#1D4ED8"
    XANH_DAM = "#1E40AF"
    XANH_NHAT = "#EFF6FF"
    CHU = "#1E293B"
    CHU_PHU = "#64748B"
    VIEN = "#E2E8F0"
    TRANG = "#FFFFFF"
    XANH_LA = "#15803D"
    DO = "#DC2626"

    def __init__(self, master, ql_tk, tai_khoan):
        super().__init__(master, bg=MAU_NEN)

        cai_dat_style(self)

        self.ql_tk = ql_tk
        self.tai_khoan = tai_khoan

        self.var_ten_dang_nhap = tk.StringVar()
        self.var_vai_tro = tk.StringVar()
        self.var_ma_sv = tk.StringVar()

        self.var_mat_khau_cu = tk.StringVar()
        self.var_mat_khau_moi = tk.StringVar()
        self.var_xac_nhan = tk.StringVar()
        self.var_loi = tk.StringVar()

        self.an_mat_khau = True
        self.cac_o_mat_khau = []

        self._tao_giao_dien()
        self.lam_moi()

    # --------------------------------------------------
    # GIAO DIỆN CHÍNH
    # --------------------------------------------------

    def _tao_giao_dien(self):
        self.columnconfigure(0, weight=1)
        self.rowconfigure(1, weight=1)

        # Tiêu đề trang
        header = tk.Frame(self, bg=MAU_NEN)
        header.grid(
            row=0,
            column=0,
            sticky="ew",
            pady=(0, 18)
        )

        tk.Label(
            header,
            text="Tài khoản của tôi",
            bg=MAU_NEN,
            fg=self.CHU,
            font=FONT_TIEU_DE,
            anchor="w",
        ).pack(anchor="w")

        tk.Label(
            header,
            text="Quản lý thông tin cá nhân và bảo mật tài khoản",
            bg=MAU_NEN,
            fg=self.CHU_PHU,
            font=FONT_NHO,
            anchor="w",
        ).pack(anchor="w", pady=(5, 0))

        # Khu vực nội dung
        content = tk.Frame(self, bg=MAU_NEN)
        content.grid(row=1, column=0, sticky="nsew")

        content.columnconfigure(0, weight=1)
        content.columnconfigure(1, weight=1)
        content.rowconfigure(1, weight=1)

        self._tao_the_ho_so(content)
        self._tao_the_thong_tin(content)
        self._tao_the_doi_mat_khau(content)

    # --------------------------------------------------
    # HỒ SƠ CÁ NHÂN
    # --------------------------------------------------

    def _tao_the_ho_so(self, parent):
        card = tk.Frame(
            parent,
            bg=self.XANH,
            highlightthickness=0,
        )
        card.grid(
            row=0,
            column=0,
            columnspan=2,
            sticky="ew",
            pady=(0, 16),
        )

        card.columnconfigure(1, weight=1)

        avatar = tk.Label(
            card,
            text="SV",
            bg="#DBEAFE",
            fg=self.XANH_DAM,
            font=("Segoe UI", 21, "bold"),
            width=4,
            height=2,
        )
        avatar.grid(
            row=0,
            column=0,
            padx=(22, 16),
            pady=20,
        )

        info = tk.Frame(card, bg=self.XANH)
        info.grid(
            row=0,
            column=1,
            sticky="w",
            pady=20,
        )

        self.lbl_ho_ten = tk.Label(
            info,
            text="Tài khoản sinh viên",
            bg=self.XANH,
            fg="white",
            font=("Segoe UI", 16, "bold"),
        )
        self.lbl_ho_ten.pack(anchor="w")

        self.lbl_thong_tin_phu = tk.Label(
            info,
            text="Thông tin tài khoản cá nhân",
            bg=self.XANH,
            fg="#DBEAFE",
            font=("Segoe UI", 10),
        )
        self.lbl_thong_tin_phu.pack(
            anchor="w",
            pady=(5, 0),
        )

        self.lbl_trang_thai = tk.Label(
            card,
            text="●  ĐANG HOẠT ĐỘNG",
            bg="#DBEAFE",
            fg=self.XANH_DAM,
            font=("Segoe UI", 9, "bold"),
            padx=12,
            pady=7,
        )
        self.lbl_trang_thai.grid(
            row=0,
            column=2,
            padx=22,
        )

    # --------------------------------------------------
    # THẺ THÔNG TIN TÀI KHOẢN
    # --------------------------------------------------

    def _tao_the_thong_tin(self, parent):
        card = self._tao_the(parent)
        card.grid(
            row=1,
            column=0,
            sticky="nsew",
            padx=(0, 8),
        )

        card.columnconfigure(0, weight=1)

        self._tao_tieu_de_the(
            card,
            "Thông tin tài khoản",
            "Thông tin đăng nhập của bạn",
            "👤",
        )

        noi_dung = tk.Frame(card, bg=self.TRANG)
        noi_dung.pack(
            fill="both",
            expand=True,
            padx=20,
            pady=(8, 20),
        )

        self._tao_truong_thong_tin(
            noi_dung,
            "Tên đăng nhập",
            self.var_ten_dang_nhap,
            0,
        )

        self._tao_truong_thong_tin(
            noi_dung,
            "Vai trò",
            self.var_vai_tro,
            1,
        )

        self.khung_ma_sv = tk.Frame(
            noi_dung,
            bg=self.TRANG,
        )

        self.khung_ma_sv.pack(
            fill="x",
            pady=(12, 0),
        )

        tk.Label(
            self.khung_ma_sv,
            text="Mã sinh viên",
            bg=self.TRANG,
            fg=self.CHU_PHU,
            font=("Segoe UI", 9, "bold"),
        ).pack(anchor="w")

        self._tao_o_doc(
            self.khung_ma_sv,
            self.var_ma_sv,
        )

        self.lbl_ma_sv = self.khung_ma_sv

        # Ghi chú
        tk.Label(
            noi_dung,
            text="Thông tin đăng nhập chỉ được xem, không thể chỉnh sửa tại đây.",
            bg=self.XANH_NHAT,
            fg=self.XANH_DAM,
            font=("Segoe UI", 9),
            justify="left",
            wraplength=300,
            padx=12,
            pady=12,
        ).pack(
            fill="x",
            pady=(22, 0),
        )

    # --------------------------------------------------
    # THẺ ĐỔI MẬT KHẨU
    # --------------------------------------------------

    def _tao_the_doi_mat_khau(self, parent):
        card = self._tao_the(parent)
        card.grid(
            row=1,
            column=1,
            sticky="nsew",
            padx=(8, 0),
        )

        card.columnconfigure(0, weight=1)

        self._tao_tieu_de_the(
            card,
            "Bảo mật tài khoản",
            "Thay đổi mật khẩu đăng nhập",
            "🔒",
        )

        noi_dung = tk.Frame(card, bg=self.TRANG)
        noi_dung.pack(
            fill="both",
            expand=True,
            padx=20,
            pady=(8, 20),
        )

        self._tao_truong_mat_khau(
            noi_dung,
            "Mật khẩu hiện tại",
            self.var_mat_khau_cu,
        )

        self._tao_truong_mat_khau(
            noi_dung,
            "Mật khẩu mới",
            self.var_mat_khau_moi,
        )

        self._tao_truong_mat_khau(
            noi_dung,
            "Xác nhận mật khẩu mới",
            self.var_xac_nhan,
        )

        # Hiện / ẩn mật khẩu
        self.var_hien_mat_khau = tk.BooleanVar(value=False)

        tk.Checkbutton(
            noi_dung,
            text="Hiển thị mật khẩu",
            variable=self.var_hien_mat_khau,
            command=self._doi_che_do_mat_khau,
            bg=self.TRANG,
            fg=self.CHU_PHU,
            activebackground=self.TRANG,
            activeforeground=self.XANH,
            selectcolor=self.TRANG,
            font=("Segoe UI", 9),
            cursor="hand2",
        ).pack(
            anchor="w",
            pady=(8, 0),
        )

        # Thông báo
        self.lbl_loi = tk.Label(
            noi_dung,
            textvariable=self.var_loi,
            bg=self.TRANG,
            fg=self.DO,
            font=("Segoe UI", 9),
            anchor="w",
            justify="left",
            wraplength=330,
        )
        self.lbl_loi.pack(
            fill="x",
            pady=(12, 0),
        )

        # Nút cập nhật
        self.btn_cap_nhat = tk.Button(
            noi_dung,
            text="Cập nhật mật khẩu",
            command=self.doi_mat_khau,
            bg=self.XANH,
            fg="white",
            activebackground=self.XANH_DAM,
            activeforeground="white",
            relief="flat",
            bd=0,
            cursor="hand2",
            font=("Segoe UI", 10, "bold"),
            padx=18,
            pady=11,
        )
        self.btn_cap_nhat.pack(
            anchor="e",
            pady=(18, 0),
        )

        self.btn_cap_nhat.bind(
            "<Enter>",
            lambda e: self.btn_cap_nhat.config(
                bg=self.XANH_DAM
            ),
        )
        self.btn_cap_nhat.bind(
            "<Leave>",
            lambda e: self.btn_cap_nhat.config(
                bg=self.XANH
            ),
        )

    # --------------------------------------------------
    # CÁC THÀNH PHẦN DÙNG CHUNG
    # --------------------------------------------------

    def _tao_the(self, parent):
        return tk.Frame(
            parent,
            bg=self.TRANG,
            highlightbackground=self.VIEN,
            highlightthickness=1,
            bd=0,
        )

    def _tao_tieu_de_the(self, parent, title, subtitle, icon):
        header = tk.Frame(parent, bg=self.TRANG)
        header.pack(
            fill="x",
            padx=20,
            pady=(20, 12),
        )

        tk.Label(
            header,
            text=icon,
            bg=self.XANH_NHAT,
            fg=self.XANH,
            font=("Segoe UI", 15),
            width=3,
            height=1,
        ).pack(side="left", padx=(0, 12))

        text_frame = tk.Frame(header, bg=self.TRANG)
        text_frame.pack(side="left", fill="x", expand=True)

        tk.Label(
            text_frame,
            text=title,
            bg=self.TRANG,
            fg=self.CHU,
            font=("Segoe UI", 12, "bold"),
        ).pack(anchor="w")

        tk.Label(
            text_frame,
            text=subtitle,
            bg=self.TRANG,
            fg=self.CHU_PHU,
            font=("Segoe UI", 9),
        ).pack(anchor="w", pady=(3, 0))

        ttk.Separator(
            parent,
            orient="horizontal",
        ).pack(
            fill="x",
            padx=20,
            pady=(0, 5),
        )

    def _tao_truong_thong_tin(
        self,
        parent,
        nhan,
        bien,
        hang,
    ):
        frame = tk.Frame(parent, bg=self.TRANG)
        frame.pack(
            fill="x",
            pady=(12, 0),
        )

        tk.Label(
            frame,
            text=nhan,
            bg=self.TRANG,
            fg=self.CHU_PHU,
            font=("Segoe UI", 9, "bold"),
        ).pack(anchor="w")

        self._tao_o_doc(frame, bien)

    def _tao_o_doc(self, parent, bien):
        entry = tk.Entry(
            parent,
            textvariable=bien,
            state="readonly",
            readonlybackground="#F8FAFC",
            fg=self.CHU,
            relief="flat",
            bd=0,
            font=("Segoe UI", 10),
            highlightthickness=1,
            highlightbackground=self.VIEN,
            highlightcolor=self.XANH,
        )
        entry.pack(
            fill="x",
            ipady=10,
            pady=(6, 0),
        )

    def _tao_truong_mat_khau(
        self,
        parent,
        nhan,
        bien,
    ):
        frame = tk.Frame(parent, bg=self.TRANG)
        frame.pack(
            fill="x",
            pady=(12, 0),
        )

        tk.Label(
            frame,
            text=nhan,
            bg=self.TRANG,
            fg=self.CHU_PHU,
            font=("Segoe UI", 9, "bold"),
        ).pack(anchor="w")

        entry = tk.Entry(
            frame,
            textvariable=bien,
            show="*",
            bg="#F8FAFC",
            fg=self.CHU,
            insertbackground=self.XANH,
            relief="flat",
            bd=0,
            font=("Segoe UI", 10),
            highlightthickness=1,
            highlightbackground=self.VIEN,
            highlightcolor=self.XANH,
        )
        entry.pack(
            fill="x",
            ipady=10,
            pady=(6, 0),
        )

        self.cac_o_mat_khau.append(entry)

    # --------------------------------------------------
    # HIỆN / ẨN MẬT KHẨU
    # --------------------------------------------------

    def _doi_che_do_mat_khau(self):
        ky_tu = "" if self.var_hien_mat_khau.get() else "*"

        for entry in self.cac_o_mat_khau:
            entry.config(show=ky_tu)

    # --------------------------------------------------
    # LÀM MỚI THÔNG TIN
    # --------------------------------------------------

    def lam_moi(self):
        self.var_ten_dang_nhap.set(
            self.tai_khoan.ten_dang_nhap
        )

        self.var_vai_tro.set(
            self.tai_khoan.nhan_vai_tro
        )

        ma_sv = getattr(
            self.tai_khoan,
            "ma_sv",
            None,
        )

        if ma_sv:
            self.var_ma_sv.set(ma_sv)
            self.khung_ma_sv.pack(
                fill="x",
                pady=(12, 0),
            )
        else:
            self.var_ma_sv.set("")
            self.khung_ma_sv.pack_forget()

        # Hiển thị tên đăng nhập trên thẻ hồ sơ
        ten = str(self.tai_khoan.ten_dang_nhap)

        self.lbl_ho_ten.config(text=ten)

        # Lấy chữ cái đầu làm avatar
        chu_cai = ten[:2].upper() if ten else "SV"

        # Avatar được tạo trong thẻ hồ sơ
        for widget in self.winfo_children():
            pass

        self.var_loi.set("")

    # --------------------------------------------------
    # ĐỔI MẬT KHẨU
    # --------------------------------------------------

    def doi_mat_khau(self):
        mat_khau_cu = self.var_mat_khau_cu.get()
        mat_khau_moi = self.var_mat_khau_moi.get()
        xac_nhan = self.var_xac_nhan.get()

        self.var_loi.set("")

        if not mat_khau_cu:
            self.var_loi.set(
                "Vui lòng nhập mật khẩu hiện tại."
            )
            return

        if len(mat_khau_moi) < 6:
            self.var_loi.set(
                "Mật khẩu mới phải có ít nhất 6 ký tự."
            )
            return

        if mat_khau_moi != xac_nhan:
            self.var_loi.set(
                "Hai lần nhập mật khẩu mới chưa khớp."
            )
            self.var_xac_nhan.set("")
            return

        if mat_khau_cu == mat_khau_moi:
            self.var_loi.set(
                "Mật khẩu mới phải khác mật khẩu hiện tại."
            )
            return

        ok, _ = thuc_hien(
            self,
            self.ql_tk.doi_mat_khau,
            self.tai_khoan,
            mat_khau_cu,
            mat_khau_moi,
        )

        if not ok:
            return

        self.var_mat_khau_cu.set("")
        self.var_mat_khau_moi.set("")
        self.var_xac_nhan.set("")

        self.var_loi.set(
            "Mật khẩu đã được cập nhật thành công."
        )
        self.lbl_loi.config(fg=self.XANH_LA)

        messagebox.showinfo(
            "Đổi mật khẩu thành công",
            "Hãy dùng mật khẩu mới ở lần đăng nhập tiếp theo.",
            parent=self.winfo_toplevel(),
        )
