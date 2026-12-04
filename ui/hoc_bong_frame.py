"""Module ui/hoc_bong_frame.py
Trang Học bổng: mọi vai trò xem được; thêm/sửa/xóa chỉ khi có quyền "sua_hoc_bong".
"""

import tkinter as tk
from tkinter import messagebox, ttk

from models.hoc_bong import HocBong, tao_hoc_bong
from services.phan_quyen import co_quyen
from ui.style_chung import cai_dat_style
from ui.theme import (FONT, FONT_NHAN_NHO, FONT_TIEU_DE_THE, KHOANG, MAU_CANH_BAO, MAU_CHU,
                      MAU_CHU_PHU, MAU_NEN, MAU_THANH_CONG, MAU_THE, tao_the)
from ui.tien_ich import dong_dang_chon, so_thuc, tao_bang, thuc_hien

CAC_COT = (
    ("ma", "Mã", 70),
    ("ten", "Tên học bổng", 210),
    ("loai", "Loại", 100),
    ("gia_tri", "Giá trị/suất (VNĐ)", 130),
    ("so_suat", "Suất", 50),
    ("dieu_kien", "Điều kiện", 190),
    ("thoi_gian", "Thời gian xét", 170),
    ("trang_thai", "Trạng thái", 110),
    ("so_ho_so", "Hồ sơ", 55),
)
MAU_TRANG_THAI = {"Đang mở": MAU_THANH_CONG, "Chưa mở": MAU_CANH_BAO,
                  "Đã đóng": MAU_CHU_PHU, "Chưa đặt thời gian": MAU_CHU_PHU}

# (khóa, nhãn, hàng, cột, số cột chiếm)
CAC_TRUONG = (
    ("ma", "Mã học bổng *", 0, 0, 1),
    ("ten", "Tên học bổng *", 0, 1, 2),
    ("loai", "Loại", 0, 3, 1),
    ("gia_tri", "Giá trị mỗi suất (VNĐ) *", 1, 0, 1),
    ("so_suat", "Số suất *", 1, 1, 1),
    ("gpa", "GPA tối thiểu *", 1, 2, 1),
    ("drl", "Điểm RL tối thiểu *", 1, 3, 1),
    ("mon", "Điểm môn tối thiểu *", 2, 0, 1),
    ("bd", "Bắt đầu (dd/mm/yyyy)", 2, 1, 1),
    ("kt", "Kết thúc (dd/mm/yyyy)", 2, 2, 1),
    ("doi_tuong", "Đối tượng", 2, 3, 1),
    ("yeu_cau", "Yêu cầu", 3, 0, 2),
    ("can_cu", "Căn cứ / nguồn điều kiện", 3, 2, 2),
    ("trong_so_gpa", "Trọng số GPA (%)", 4, 0, 1),
    ("trong_so_drl", "Trọng số ĐRL (%)", 4, 1, 1),
    ("trong_so_mon", "Trọng số môn thấp nhất (%)", 4, 2, 1),
)
MAC_DINH = {
    "so_suat": "1", "mon": "5",
    "trong_so_gpa": "60", "trong_so_drl": "25", "trong_so_mon": "15",
}


class HocBongFrame(tk.Frame):
    def __init__(self, master, ql_hb, xet, tai_khoan):
        super().__init__(master, bg=MAU_NEN)
        cai_dat_style(self)
        self.ql_hb = ql_hb
        self.xet = xet
        self.tai_khoan = tai_khoan
        self.duoc_sua = co_quyen(tai_khoan, "sua_hoc_bong")
        self._ma_chon = None
        self.columnconfigure(0, weight=1)
        self.rowconfigure(0, weight=1)

        self._tao_bang()
        duoi = tk.Frame(self, bg=MAU_NEN)
        duoi.grid(row=1, column=0, sticky="ew", pady=(KHOANG, 0))
        duoi.columnconfigure(0, weight=3)
        duoi.columnconfigure(1, weight=2)
        if self.duoc_sua:
            self._tao_form(duoi)
            self._tao_chi_tiet(duoi, cot=1)
        else:
            self._tao_chi_tiet(duoi, cot=0, gop=2)
        self.lam_moi()

    # ---------- Giao diện ----------
    def _tao_bang(self):
        the = tao_the(self)
        the.grid(row=0, column=0, sticky="nsew")
        the.columnconfigure(0, weight=1)
        the.rowconfigure(0, weight=1)
        noi = tk.Frame(the, bg=MAU_THE)
        noi.grid(row=0, column=0, sticky="nsew", padx=1, pady=1)
        self.bang = tao_bang(noi, CAC_COT, chieu_cao=8)
        for khoa, mau in MAU_TRANG_THAI.items():
            self.bang.tag_configure(khoa, foreground=mau)
        self.bang.bind("<<TreeviewSelect>>", self._chon_dong)

    def _tao_form(self, master):
        the = tao_the(master)
        the.grid(row=0, column=0, sticky="nsew", padx=(0, KHOANG * 2))
        the.columnconfigure(0, weight=1)
        noi = tk.Frame(the, bg=MAU_THE)
        noi.grid(row=0, column=0, sticky="nsew", padx=18, pady=(10, 12))
        for c in range(4):
            noi.columnconfigure(c, weight=1, uniform="o")
        tk.Label(noi, text="Thông tin học bổng", bg=MAU_THE, fg=MAU_CHU, font=FONT_TIEU_DE_THE,
                 anchor="w").grid(row=0, column=0, columnspan=4, sticky="w", pady=(0, 6))

        self.bien = {k: tk.StringVar() for k, *_ in CAC_TRUONG}
        self.o_nhap = {}
        for khoa, nhan, hang, cot, gop in CAC_TRUONG:
            khung = tk.Frame(noi, bg=MAU_THE)
            khung.grid(row=hang + 1, column=cot, columnspan=gop, sticky="ew",
                       padx=(0, KHOANG * 2), pady=(0, 6))
            khung.columnconfigure(0, weight=1)
            tk.Label(khung, text=nhan.upper(), bg=MAU_THE, fg=MAU_CHU_PHU, font=FONT_NHAN_NHO,
                     anchor="w").grid(row=0, column=0, sticky="w", pady=(0, 3))
            o = ttk.Entry(khung, textvariable=self.bien[khoa])
            o.grid(row=1, column=0, sticky="ew")
            self.o_nhap[khoa] = o

        tk.Label(
            noi,
            text="Ba trọng số phải cộng đúng 100%. Điểm xét chuẩn hóa về thang 100.",
            bg=MAU_THE, fg=MAU_CHU_PHU, font=FONT_NHAN_NHO, anchor="w",
        ).grid(row=6, column=0, columnspan=4, sticky="ew", pady=(0, 4))

        self.var_can_minh_chung = tk.BooleanVar(value=False)
        ttk.Checkbutton(
            noi, text="Bắt buộc cung cấp minh chứng", variable=self.var_can_minh_chung,
            style="The.TCheckbutton",
        ).grid(row=7, column=0, columnspan=2, sticky="w")

        self.var_tu_dong = tk.BooleanVar(value=True)
        ttk.Checkbutton(noi, text="Xét tự động hàng loạt theo điểm", variable=self.var_tu_dong,
                        style="The.TCheckbutton").grid(row=7, column=2, columnspan=2, sticky="w")

        khung_nut = ttk.Frame(noi, style="The.TFrame")
        khung_nut.grid(row=8, column=0, columnspan=4, sticky="ew", pady=(6, 0))
        for c in range(4):
            khung_nut.columnconfigure(c, weight=1, uniform="nut")
        self.nut_them = ttk.Button(khung_nut, text="Thêm", style="Chinh.TButton", command=self.them)
        self.nut_sua = ttk.Button(khung_nut, text="Cập nhật", style="Chinh.TButton", command=self.cap_nhat)
        self.nut_xoa = ttk.Button(khung_nut, text="Xóa", style="Xoa.TButton", command=self.xoa)
        self.nut_moi = ttk.Button(khung_nut, text="Làm mới form", command=self.lam_moi_form)
        for c, nut in enumerate((self.nut_them, self.nut_sua, self.nut_xoa, self.nut_moi)):
            nut.grid(row=0, column=c, sticky="ew", padx=(0 if c == 0 else 4, 0))
        self.lam_moi_form()

    def _tao_chi_tiet(self, master, cot, gop=1):
        the = tao_the(master)
        the.grid(row=0, column=cot, columnspan=gop, sticky="nsew")
        the.columnconfigure(0, weight=1)
        noi = tk.Frame(the, bg=MAU_THE)
        noi.grid(row=0, column=0, sticky="nsew", padx=18, pady=(10, 12))
        noi.columnconfigure(0, weight=1)
        tk.Label(noi, text="CHI TIẾT ĐANG CHỌN", bg=MAU_THE, fg=MAU_CHU_PHU, font=FONT_NHAN_NHO,
                 anchor="w").grid(row=0, column=0, sticky="w")
        self.var_chi_tiet = tk.StringVar(value="Chọn một học bổng trong bảng để xem chi tiết.")
        tk.Label(noi, textvariable=self.var_chi_tiet, bg=MAU_THE, fg=MAU_CHU, font=FONT,
                 justify="left", anchor="nw", wraplength=430).grid(row=1, column=0, sticky="nw", pady=(6, 0))

    # ---------- Dữ liệu ----------
    def lam_moi(self):
        ok, _ = thuc_hien(self, self.ql_hb.doc_du_lieu)
        if not ok:
            return
        self.bang.delete(*self.bang.get_children())
        for hb in self.ql_hb.danh_sach:
            tt = hb.trang_thai_xet()
            self.bang.insert("", "end", iid=hb.ma_hoc_bong, tags=(tt,), values=(
                hb.ma_hoc_bong, hb.ten_hoc_bong, hb.loai or "—", f"{hb.gia_tri:,.0f}", hb.so_suat,
                f"GPA ≥ {hb.gpa_toi_thieu:g} · ĐRL ≥ {hb.diem_ren_luyen_toi_thieu:g} · "
                f"môn ≥ {hb.diem_mon_toi_thieu:g}",
                hb.thoi_gian_xet(), tt, len(self.xet.ho_so_cua_hoc_bong(hb.ma_hoc_bong))))
        if self._ma_chon and self.bang.exists(self._ma_chon):
            self.bang.selection_set(self._ma_chon)
        else:
            self._ma_chon = None
            self.var_chi_tiet.set("Chọn một học bổng trong bảng để xem chi tiết.")
            if self.duoc_sua:
                self.lam_moi_form()

    def _chon_dong(self, _e=None):
        ma = dong_dang_chon(self.bang)
        hb = self.ql_hb.tim_hoc_bong(ma) if ma else None
        if hb is None:
            return
        self._ma_chon = hb.ma_hoc_bong
        self.var_chi_tiet.set(hb.mo_ta_chi_tiet())
        if not self.duoc_sua:
            return
        gia_tri = {"ma": hb.ma_hoc_bong, "ten": hb.ten_hoc_bong, "loai": hb.loai,
                   "gia_tri": f"{hb.gia_tri:.0f}", "so_suat": str(hb.so_suat),
                   "gpa": f"{hb.gpa_toi_thieu:g}", "drl": f"{hb.diem_ren_luyen_toi_thieu:g}",
                   "mon": f"{hb.diem_mon_toi_thieu:g}", "bd": hb.ngay_bat_dau, "kt": hb.ngay_ket_thuc,
                   "doi_tuong": hb.doi_tuong, "yeu_cau": hb.yeu_cau, "can_cu": hb.can_cu,
                   "trong_so_gpa": f"{hb.trong_so_gpa:g}",
                   "trong_so_drl": f"{hb.trong_so_ren_luyen:g}",
                   "trong_so_mon": f"{hb.trong_so_mon:g}"}
        for k, v in gia_tri.items():
            self.bien[k].set(v)
        self.var_tu_dong.set(bool(hb.xet_tu_dong))
        self.var_can_minh_chung.set(bool(hb.can_minh_chung))
        self.o_nhap["ma"].configure(state="readonly")  # mã là khóa chính
        self._cap_nhat_nut()

    # ---------- Form ----------
    def lam_moi_form(self):
        self._ma_chon = None
        for k, var in self.bien.items():
            var.set(MAC_DINH.get(k, ""))
        self.var_tu_dong.set(True)
        self.var_can_minh_chung.set(False)
        self.o_nhap["ma"].configure(state="normal")
        if self.bang.selection():
            self.bang.selection_remove(*self.bang.selection())
        self._cap_nhat_nut()
        self.o_nhap["ma"].focus_set()

    def _cap_nhat_nut(self):
        co_chon = self._ma_chon is not None
        self.nut_them.state(["disabled"] if co_chon else ["!disabled"])
        self.nut_sua.state(["!disabled"] if co_chon else ["disabled"])
        self.nut_xoa.state(["!disabled"] if co_chon else ["disabled"])

    def _doc_form(self):
        v = {k: var.get().strip() for k, var in self.bien.items()}
        so_suat = so_thuc(v["so_suat"], "Số suất")
        if so_suat != int(so_suat):
            raise ValueError("Số suất phải là số nguyên.")
        return tao_hoc_bong(
            v["ma"], v["ten"], so_thuc(
                                   v["gia_tri"].replace(" ", "").replace(".", "").replace(",", ""),
                                   "Giá trị mỗi suất"
                               ),
            so_thuc(v["gpa"], "GPA tối thiểu"), so_thuc(v["drl"], "Điểm rèn luyện tối thiểu"),
            so_suat=int(so_suat), loai=v["loai"], doi_tuong=v["doi_tuong"], yeu_cau=v["yeu_cau"],
            diem_mon_toi_thieu=so_thuc(v["mon"], "Điểm môn tối thiểu"),
            ngay_bat_dau=v["bd"], ngay_ket_thuc=v["kt"], can_cu=v["can_cu"],
            xet_tu_dong=self.var_tu_dong.get(),
            trong_so_gpa=so_thuc(v["trong_so_gpa"], "Trọng số GPA"),
            trong_so_ren_luyen=so_thuc(v["trong_so_drl"], "Trọng số ĐRL"),
            trong_so_mon=so_thuc(v["trong_so_mon"], "Trọng số môn thấp nhất"),
            can_minh_chung=self.var_can_minh_chung.get(),
        )

    def them(self):
        ok, _ = thuc_hien(self, lambda: self.ql_hb.them_hoc_bong(self.tai_khoan, self._doc_form()))
        if ok:
            messagebox.showinfo("Thành công", "Đã thêm học bổng.", parent=self)
            self.lam_moi_form()
            self.lam_moi()

    def cap_nhat(self):
        ma = self._ma_chon
        if ma is None:
            return
        if self.xet.co_ho_so_hoc_bong(ma) and not messagebox.askyesno(
                "Học bổng đã có hồ sơ",
                "Đã có hồ sơ nộp cho học bổng này.\nThay đổi điều kiện/số suất sẽ áp dụng "
                "cho lần xếp hạng sau. Tiếp tục?", parent=self):
            return
        ok, _ = thuc_hien(self, lambda: self.ql_hb.sua_hoc_bong(self.tai_khoan, self._doc_form()))
        if ok:
            messagebox.showinfo("Thành công", f"Đã cập nhật học bổng {ma}.", parent=self)
            self.lam_moi()
            if self.bang.exists(ma):
                self.bang.selection_set(ma)

    def xoa(self):
        ma = self._ma_chon
        if ma is None:
            return
        if not messagebox.askyesno("Xác nhận xóa", f"Xóa học bổng {ma}?\nThao tác không thể hoàn tác.",
                                   parent=self):
            return
        ok, _ = thuc_hien(self, self.ql_hb.xoa_hoc_bong, self.tai_khoan, ma,
                          co_ho_so=self.xet.co_ho_so_hoc_bong)
        if ok:
            messagebox.showinfo("Thành công", f"Đã xóa học bổng {ma}.", parent=self)
            self.lam_moi_form()
            self.lam_moi()