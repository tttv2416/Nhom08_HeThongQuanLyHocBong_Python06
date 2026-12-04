"""Trang quản lý tài khoản và phân quyền theo vai trò."""

import tkinter as tk
from tkinter import filedialog, messagebox, simpledialog, ttk

from models.tai_khoan import (
    CAN_BO,
    HOI_DONG,
    NHAN_VAI_TRO,
    QUAN_TRI,
)
from services.phan_quyen import MO_TA_QUYEN, QUYEN
from ui.style_chung import cai_dat_style
from ui.theme import (
    FONT,
    FONT_DAM_NHO,
    FONT_NHO,
    FONT_TIEU_DE,
    KHOANG,
    MAU_CHINH,
    MAU_CHU,
    MAU_CHU_PHU,
    MAU_NEN,
    MAU_THE,
    tao_the,
)
from ui.tien_ich import dong_dang_chon, thuc_hien


CAC_VAI_TRO_TAO = (QUAN_TRI, CAN_BO, HOI_DONG)
CAC_COT = (
    ("ten_dang_nhap", "Tên đăng nhập", 130),
    ("ho_ten", "Họ và tên", 190),
    ("vai_tro", "Vai trò", 150),
    ("ma_sv", "Mã sinh viên", 120),
    ("trang_thai", "Trạng thái", 100),
)


class PhanQuyenFrame(tk.Frame):
    """Quản trị tài khoản; các thay đổi đều đi qua QuanLyTaiKhoan."""

    def __init__(self, master, ql_tk, tai_khoan):
        super().__init__(master, bg=MAU_NEN)
        cai_dat_style(self)
        self.ql_tk = ql_tk
        self.tai_khoan = tai_khoan
        self._theo_ten = {}
        self._tao_giao_dien()
        self.lam_moi()

    def _tao_giao_dien(self):
        self.columnconfigure(0, weight=1)
        self.rowconfigure(1, weight=1)

        dau = tk.Frame(self, bg=MAU_NEN)
        dau.grid(row=0, column=0, sticky="ew", pady=(0, KHOANG))
        dau.columnconfigure(0, weight=1)
        tk.Label(
            dau,
            text="Quản lý tài khoản",
            bg=MAU_NEN,
            fg=MAU_CHU,
            font=FONT_TIEU_DE,
            anchor="w",
        ).grid(row=0, column=0, sticky="w")
        tk.Label(
            dau,
            text="Tài khoản nhân sự và cấp mã tự đăng ký cho sinh viên.",
            bg=MAU_NEN,
            fg=MAU_CHU_PHU,
            font=FONT_NHO,
            anchor="w",
        ).grid(row=1, column=0, sticky="w", pady=(3, 0))
        ttk.Button(dau, text="Làm mới", command=self.lam_moi).grid(
            row=0, column=1, rowspan=2, sticky="e", padx=(KHOANG, 0)
        )
        ttk.Button(
            dau,
            text="Tạo mã kích hoạt hàng loạt",
            command=self.tao_ma_kich_hoat,
        ).grid(row=0, column=2, rowspan=2, sticky="e", padx=(KHOANG, 0))
        ttk.Button(
            dau,
            text="Trạng thái mã",
            command=self.xem_trang_thai_ma,
        ).grid(row=0, column=3, rowspan=2, sticky="e", padx=(KHOANG, 0))

        the_ds = tao_the(self)
        the_ds.grid(row=1, column=0, sticky="nsew")
        the_ds.columnconfigure(0, weight=1)
        the_ds.rowconfigure(0, weight=1)
        noi_ds = tk.Frame(the_ds, bg=MAU_THE)
        noi_ds.grid(row=0, column=0, sticky="nsew", padx=1, pady=1)
        noi_ds.columnconfigure(0, weight=1)
        noi_ds.rowconfigure(0, weight=1)
        self.bang = ttk.Treeview(
            noi_ds,
            columns=[cot[0] for cot in CAC_COT],
            show="headings",
            selectmode="browse",
            height=9,
        )
        for khoa, nhan, rong in CAC_COT:
            self.bang.heading(khoa, text=nhan)
            self.bang.column(khoa, width=rong, minwidth=70, anchor="w")
        cuon = ttk.Scrollbar(noi_ds, orient="vertical", command=self.bang.yview)
        self.bang.configure(yscrollcommand=cuon.set)
        self.bang.grid(row=0, column=0, sticky="nsew")
        cuon.grid(row=0, column=1, sticky="ns")
        self.bang.bind("<<TreeviewSelect>>", self._chon_tai_khoan)

        duoi = tk.Frame(self, bg=MAU_NEN)
        duoi.grid(row=2, column=0, sticky="ew", pady=(KHOANG, 0))
        duoi.columnconfigure(0, weight=3)
        duoi.columnconfigure(1, weight=2)
        self._tao_form_tao_moi(duoi)
        self._tao_chi_tiet(duoi)

    def _tao_form_tao_moi(self, master):
        the = tao_the(master)
        the.grid(row=0, column=0, sticky="nsew", padx=(0, KHOANG))
        noi = tk.Frame(the, bg=MAU_THE)
        noi.grid(row=0, column=0, sticky="nsew", padx=16, pady=12)
        noi.columnconfigure(1, weight=1)
        tk.Label(
            noi,
            text="TẠO TÀI KHOẢN",
            bg=MAU_THE,
            fg=MAU_CHU,
            font=FONT_DAM_NHO,
            anchor="w",
        ).grid(row=0, column=0, columnspan=2, sticky="w", pady=(0, KHOANG))

        self.var_ten = tk.StringVar()
        self.var_ho_ten = tk.StringVar()
        self.var_vai_tro = tk.StringVar(value=NHAN_VAI_TRO[CAN_BO])
        self.var_mat_khau = tk.StringVar()
        cac_truong = (
            ("Tên đăng nhập", ttk.Entry(noi, textvariable=self.var_ten)),
            ("Họ và tên", ttk.Entry(noi, textvariable=self.var_ho_ten)),
            (
                "Vai trò",
                ttk.Combobox(
                    noi,
                    textvariable=self.var_vai_tro,
                    values=[NHAN_VAI_TRO[v] for v in CAC_VAI_TRO_TAO],
                    state="readonly",
                ),
            ),
            (
                "Mật khẩu tạm",
                ttk.Entry(noi, textvariable=self.var_mat_khau, show="•"),
            ),
        )
        for hang, (nhan, widget) in enumerate(cac_truong, start=1):
            tk.Label(
                noi, text=nhan, bg=MAU_THE, fg=MAU_CHU_PHU, font=FONT_NHO, anchor="w"
            ).grid(row=hang, column=0, sticky="w", padx=(0, KHOANG), pady=3)
            widget.grid(row=hang, column=1, sticky="ew", pady=3)

        ttk.Button(
            noi,
            text="Tạo tài khoản",
            style="Chinh.TButton",
            command=self.tao_tai_khoan,
        ).grid(row=5, column=1, sticky="e", pady=(KHOANG, 0))

    def _tao_chi_tiet(self, master):
        the = tao_the(master)
        the.grid(row=0, column=1, sticky="nsew", padx=(KHOANG, 0))
        noi = tk.Frame(the, bg=MAU_THE)
        noi.grid(row=0, column=0, sticky="nsew", padx=16, pady=12)
        noi.columnconfigure(0, weight=1)
        tk.Label(
            noi,
            text="TÀI KHOẢN ĐANG CHỌN",
            bg=MAU_THE,
            fg=MAU_CHU_PHU,
            font=FONT_NHO,
            anchor="w",
        ).grid(row=0, column=0, sticky="w")
        self.var_chi_tiet = tk.StringVar(value="Chọn tài khoản để xem quyền và thao tác quản lý.")
        tk.Label(
            noi,
            textvariable=self.var_chi_tiet,
            bg=MAU_THE,
            fg=MAU_CHU,
            font=FONT,
            justify="left",
            anchor="nw",
            wraplength=360,
        ).grid(row=1, column=0, sticky="ew", pady=(5, KHOANG))

        nut = ttk.Frame(noi, style="The.TFrame")
        nut.grid(row=2, column=0, sticky="ew")
        for cot in (0, 1):
            nut.columnconfigure(cot, weight=1)
        self.nut_trang_thai = ttk.Button(nut, text="Khóa / mở khóa", command=self.doi_trang_thai)
        self.nut_dat_lai = ttk.Button(nut, text="Đặt lại mật khẩu", command=self.dat_lai_mat_khau)
        self.nut_xoa = ttk.Button(nut, text="Xóa tài khoản", style="Xoa.TButton", command=self.xoa_tai_khoan)
        self.nut_trang_thai.grid(row=0, column=0, sticky="ew", padx=(0, 4), pady=2)
        self.nut_dat_lai.grid(row=0, column=1, sticky="ew", padx=(4, 0), pady=2)
        self.nut_xoa.grid(row=1, column=0, columnspan=2, sticky="ew", pady=(4, 0))
        self._cap_nhat_nut()

    def lam_moi(self):
        ok, ds = thuc_hien(self, self.ql_tk.danh_sach, self.tai_khoan)
        if not ok:
            return
        dang_chon = dong_dang_chon(self.bang)
        self._theo_ten = {tk_obj.ten_dang_nhap: tk_obj for tk_obj in ds}
        self.bang.delete(*self.bang.get_children())
        for tk_obj in ds:
            self.bang.insert(
                "",
                "end",
                iid=tk_obj.ten_dang_nhap,
                values=(
                    tk_obj.ten_dang_nhap,
                    tk_obj.ho_ten,
                    tk_obj.nhan_vai_tro,
                    tk_obj.ma_sv or "—",
                    "Đang hoạt động" if tk_obj.hoat_dong else "Đã khóa",
                ),
            )
        if dang_chon and self.bang.exists(dang_chon):
            self.bang.selection_set(dang_chon)
            self._hien_chi_tiet(dang_chon)
        else:
            self.var_chi_tiet.set("Chọn tài khoản để xem quyền và thao tác quản lý.")
        self._cap_nhat_nut()

    def _chon_tai_khoan(self, _event=None):
        self._hien_chi_tiet(dong_dang_chon(self.bang))
        self._cap_nhat_nut()

    def _hien_chi_tiet(self, ten):
        tk_obj = self._theo_ten.get(ten)
        if tk_obj is None:
            return
        quyen = [
            MO_TA_QUYEN[k]
            for k, cac_vai_tro in QUYEN.items()
            if tk_obj.vai_tro in cac_vai_tro
        ]
        self.var_chi_tiet.set(
            f"{tk_obj.ho_ten} · {tk_obj.nhan_vai_tro}\n"
            f"Trạng thái: {'Đang hoạt động' if tk_obj.hoat_dong else 'Đã khóa'}\n\n"
            "Quyền theo vai trò:\n• " + "\n• ".join(quyen)
        )

    def _tai_khoan_dang_chon(self):
        return self._theo_ten.get(dong_dang_chon(self.bang))

    def _cap_nhat_nut(self):
        tk_obj = self._tai_khoan_dang_chon() if hasattr(self, "bang") else None
        co_chon = tk_obj is not None
        la_minh = co_chon and tk_obj.ten_dang_nhap == self.tai_khoan.ten_dang_nhap
        self.nut_trang_thai.state(["!disabled"] if co_chon and not la_minh else ["disabled"])
        self.nut_dat_lai.state(["!disabled"] if co_chon else ["disabled"])
        self.nut_xoa.state(["!disabled"] if co_chon and not la_minh else ["disabled"])

    def tao_tai_khoan(self):
        nhan_vai_tro = self.var_vai_tro.get()
        vai_tro = next(
            (v for v in CAC_VAI_TRO_TAO if NHAN_VAI_TRO[v] == nhan_vai_tro),
            None,
        )
        if vai_tro is None:
            messagebox.showwarning("Vai trò không hợp lệ", "Hãy chọn một vai trò.", parent=self)
            return
        ok, tk_obj = thuc_hien(
            self,
            self.ql_tk.tao_tai_khoan,
            self.tai_khoan,
            self.var_ten.get().strip(),
            self.var_ho_ten.get().strip(),
            vai_tro,
            self.var_mat_khau.get(),
            "",
        )
        if not ok:
            return
        messagebox.showinfo(
            "Đã tạo tài khoản",
            f"Tài khoản {tk_obj.ten_dang_nhap} đã được tạo với vai trò {tk_obj.nhan_vai_tro}.",
            parent=self,
        )
        self.var_ten.set("")
        self.var_ho_ten.set("")
        self.var_mat_khau.set("")
        self.lam_moi()
        if self.bang.exists(tk_obj.ten_dang_nhap):
            self.bang.selection_set(tk_obj.ten_dang_nhap)
            self._hien_chi_tiet(tk_obj.ten_dang_nhap)

    def tao_ma_kich_hoat(self):
        """Cấp mã mới và xuất CSV để phân phối qua email/cổng học tập của trường."""
        duong_dan = filedialog.asksaveasfilename(
            parent=self,
            title="Lưu danh sách mã kích hoạt",
            defaultextension=".csv",
            initialfile="ma_kich_hoat_sinh_vien.csv",
            filetypes=[("CSV (mở bằng Excel)", "*.csv")],
        )
        if not duong_dan:
            return
        if not messagebox.askyesno(
            "Tạo mã kích hoạt",
            "Sẽ tạo mã mới cho tất cả sinh viên chưa có tài khoản; mã chưa dùng trước đó "
            "của các sinh viên này sẽ bị vô hiệu.\n\n"
            "File CSV chứa mã ở dạng đọc được. Hãy chỉ phân phối qua email trường hoặc "
            "cổng học tập chính thức và xóa file sau khi gửi. Ứng dụng không tự gửi email.\n\n"
            "Tiếp tục?",
            parent=self,
        ):
            return

        ok, danh_sach = thuc_hien(
            self,
            self.ql_tk.tao_ma_kich_hoat_hang_loat,
            self.tai_khoan,
        )
        if not ok:
            return
        ok, _ = thuc_hien(
            self,
            self.ql_tk.xuat_ma_kich_hoat_csv,
            self.tai_khoan,
            danh_sach,
            duong_dan,
        )
        if not ok:
            messagebox.showwarning(
                "Chưa xuất được danh sách",
                "Mã đã được tạo nhưng không thể xem lại từ ứng dụng. "
                "Hãy chọn vị trí lưu hợp lệ rồi tạo mã mới để xuất lại.",
                parent=self,
            )
            return
        messagebox.showinfo(
            "Đã tạo danh sách mã",
            f"Đã xuất {len(danh_sach)} mã kích hoạt vào file CSV.\n"
            "Mã có hạn dùng 14 ngày; mỗi mã chỉ dùng một lần. "
            "Hãy phân phối riêng cho từng sinh viên qua kênh chính thức của trường.",
            parent=self,
        )

    def xem_trang_thai_ma(self):
        ok, danh_sach = thuc_hien(
            self,
            self.ql_tk.danh_sach_ma_kich_hoat,
            self.tai_khoan,
        )
        if not ok:
            return
        if not danh_sach:
            messagebox.showinfo(
                "Chưa có mã kích hoạt",
                "Chưa cấp mã kích hoạt nào cho sinh viên.",
                parent=self,
            )
            return

        cua_so = tk.Toplevel(self)
        cua_so.title("Trạng thái mã kích hoạt")
        cua_so.geometry("1040x460")
        cua_so.minsize(820, 320)
        cua_so.transient(self.winfo_toplevel())
        khung = tk.Frame(cua_so, bg=MAU_NEN)
        khung.pack(fill="both", expand=True, padx=16, pady=16)
        tk.Label(
            khung,
            text="Mã kích hoạt theo sinh viên",
            bg=MAU_NEN,
            fg=MAU_CHU,
            font=FONT_DAM_NHO,
            anchor="w",
        ).pack(fill="x")
        tk.Label(
            khung,
            text="Mã gốc chỉ có trong file CSV lúc cấp; trạng thái dưới đây giúp quản trị viên biết "
                 "mã còn dùng được hay cần cấp lại.",
            bg=MAU_NEN,
            fg=MAU_CHU_PHU,
            font=FONT_NHO,
            anchor="w",
            justify="left",
            wraplength=980,
        ).pack(fill="x", pady=(4, 10))

        khung_bang = tk.Frame(khung, bg=MAU_NEN)
        khung_bang.pack(fill="both", expand=True)
        khung_bang.rowconfigure(0, weight=1)
        khung_bang.columnconfigure(0, weight=1)
        cot = ("ho_ten", "ma_sv", "het_han", "trang_thai")
        bang = ttk.Treeview(khung_bang, columns=cot, show="headings")
        for khoa, nhan, rong in (
            ("ho_ten", "Họ tên sinh viên", 210),
            ("ma_sv", "Mã SV", 115),
            ("het_han", "Hạn dùng", 100),
            ("trang_thai", "Trạng thái", 120),
        ):
            bang.heading(khoa, text=nhan)
            bang.column(khoa, width=rong, minwidth=80, anchor="w")
        cuon = ttk.Scrollbar(khung_bang, orient="vertical", command=bang.yview)
        bang.configure(yscrollcommand=cuon.set)
        bang.grid(row=0, column=0, sticky="nsew")
        cuon.grid(row=0, column=1, sticky="ns")
        for dong in danh_sach:
            bang.insert(
                "",
                "end",
                values=(
                    dong["ho_ten"],
                    dong["ma_sv"],
                    dong["het_han"],
                    dong["trang_thai"],
                ),
            )

    def doi_trang_thai(self):
        tk_obj = self._tai_khoan_dang_chon()
        if tk_obj is None:
            return
        mo_khoa = not tk_obj.hoat_dong
        hanh_dong = "mở khóa" if mo_khoa else "khóa"
        if not messagebox.askyesno(
            "Xác nhận",
            f"{hanh_dong.capitalize()} tài khoản {tk_obj.ten_dang_nhap}?",
            parent=self,
        ):
            return
        ok, _ = thuc_hien(
            self,
            self.ql_tk.dat_trang_thai,
            self.tai_khoan,
            tk_obj.ten_dang_nhap,
            mo_khoa,
        )
        if ok:
            self.lam_moi()

    def dat_lai_mat_khau(self):
        tk_obj = self._tai_khoan_dang_chon()
        if tk_obj is None:
            return
        mat_khau = simpledialog.askstring(
            "Đặt lại mật khẩu",
            f"Mật khẩu mới cho {tk_obj.ten_dang_nhap} (tối thiểu 6 ký tự):",
            parent=self,
            show="•",
        )
        if mat_khau is None:
            return
        ok, _ = thuc_hien(
            self,
            self.ql_tk.dat_lai_mat_khau,
            self.tai_khoan,
            tk_obj.ten_dang_nhap,
            mat_khau,
        )
        if ok:
            messagebox.showinfo("Thành công", "Đã đặt lại mật khẩu.", parent=self)

    def xoa_tai_khoan(self):
        tk_obj = self._tai_khoan_dang_chon()
        if tk_obj is None:
            return
        if not messagebox.askyesno(
            "Xóa tài khoản",
            f"Xóa tài khoản {tk_obj.ten_dang_nhap}?\nThao tác này không thể hoàn tác.",
            parent=self,
        ):
            return
        ok, _ = thuc_hien(self, self.ql_tk.xoa, self.tai_khoan, tk_obj.ten_dang_nhap)
        if ok:
            self.lam_moi()
