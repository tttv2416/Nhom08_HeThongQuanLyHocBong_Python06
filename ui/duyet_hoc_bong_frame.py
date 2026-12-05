
"""Màn hình hàng đợi dành cho cán bộ theo dõi và Hội đồng duyệt quyết định."""

import tkinter as tk
from tkinter import filedialog, messagebox, simpledialog, ttk

from models.ho_so_hoc_bong import HoSoHocBong as HS
from services.phan_quyen import co_quyen
from services.xuat_ket_qua_hoc_bong import xuat_danh_sach_trung_tuyen
from ui.score_meter import ScoreMeter
from ui.style_chung import cai_dat_style
from ui.theme import (
    FONT, FONT_DAM_NHO, FONT_NHO, FONT_NHAN_NHO, FONT_SO_LON,
    FONT_TIEU_DE, FONT_TIEU_DE_THE, KHOANG, MAU_CANH_BAO, MAU_CHINH,
    MAU_CHU, MAU_CHU_PHU, MAU_NEN, MAU_THANH_CONG, MAU_THE, tao_the,
)
from ui.tien_ich import dong_dang_chon, tao_bang, tao_danh_sach_tep, thuc_hien


TAT_CA_HB = "Tất cả học bổng"
TAT_CA_TT = "Tất cả trạng thái"
CHO_HOI_DONG = "Đề xuất / Dự bị"

CAC_COT = (
    ("ma_ho_so", "Mã hồ sơ", 90),
    ("ma_sv", "Mã SV", 95),
    ("ho_ten", "Sinh viên", 160),
    ("hoc_bong", "Học bổng", 190),
    ("diem_xet", "Điểm /100", 90),
    ("thu_hang", "Hạng", 70),
    ("trang_thai", "Trạng thái", 110),
    ("ghi_chu_ngan", "Ghi chú / Lý do", 220),
)

MAU_TT = {
    HS.DE_XUAT: MAU_CHINH,
    HS.DU_BI: MAU_CANH_BAO,
    HS.DA_DUYET: MAU_THANH_CONG,
    HS.TU_CHOI: "#E11D48",
    HS.KHONG_DAT: MAU_CHU_PHU,
}


def _thu_hang(hs):
    try:
        if hs.ghi_chu and hs.ghi_chu.startswith("Hạng"):
            return int(hs.ghi_chu.split("·", 1)[0].split()[1])
    except (IndexError, ValueError, AttributeError):
        pass
    return 10 ** 6


def _rut_gon(text, gioi_han=42):
    if not text:
        return "—"
    text = " ".join(str(text).split())
    if len(text) <= gioi_han:
        return text
    return text[:gioi_han - 1] + "…"


def _ghi_chu_hien_thi(hs):
    """Ưu tiên lý do từ chối / kết quả, sau đó ghi chú xếp hạng."""
    if hs.trang_thai == HS.TU_CHOI:
        return hs.ghi_chu or hs.ly_do or "Đã từ chối (chưa ghi lý do)"
    if hs.trang_thai == HS.KHONG_DAT:
        return hs.ghi_chu or "Không đạt điều kiện"
    if hs.ghi_chu:
        return hs.ghi_chu
    if hs.ly_do:
        return hs.ly_do
    return ""


class DuyetHocBongFrame(tk.Frame):
    """Hàng đợi xét duyệt; quyết định chỉ hiển thị cho vai trò Hội đồng."""

    def __init__(self, master, xet, ql_hb, ql_sv, tai_khoan, mo_ho_so=None):
        super().__init__(master, bg=MAU_NEN)
        cai_dat_style(self)

        self.xet = xet
        self.ql_hb = ql_hb
        self.ql_sv = ql_sv
        self.tai_khoan = tai_khoan
        self.mo_ho_so = mo_ho_so

        self._ma_hb_theo_nhan = {TAT_CA_HB: None}
        self._cac_hang = {}

        self._duoc_duyet = co_quyen(tai_khoan, "phe_duyet")
        self._duoc_xep_hang = co_quyen(tai_khoan, "xep_hang")
        self._duoc_xuat = co_quyen(tai_khoan, "xuat_ket_qua")

        self.columnconfigure(0, weight=1)
        self.rowconfigure(3, weight=1)

        self._tao_tieu_de()
        self._tao_kpi()
        self._tao_bo_loc()
        self._tao_bang()
        self._tao_chi_tiet()

        self.lam_moi()

    def _tao_tieu_de(self):
        khung = tk.Frame(self, bg=MAU_NEN)
        khung.grid(row=0, column=0, sticky="ew", pady=(0, KHOANG))
        khung.columnconfigure(0, weight=1)

        tk.Label(
            khung,
            text="Hội đồng xét duyệt học bổng",
            bg=MAU_NEN,
            fg=MAU_CHU,
            font=FONT_TIEU_DE,
            anchor="w",
        ).grid(row=0, column=0, sticky="ew")

        tk.Label(
            khung,
            text=(
                "Đọc hồ sơ từ data/ho_so.json; quyết định được lưu ngay. "
                "Rà soát điểm và minh chứng trước khi duyệt. "
                "Nhấn đúp vào một dòng để xem chi tiết hồ sơ."
            ),
            bg=MAU_NEN,
            fg=MAU_CHU_PHU,
            font=FONT,
            anchor="w",
        ).grid(row=1, column=0, sticky="ew", pady=(3, 0))

        if not self._duoc_duyet:
            tk.Label(
                khung,
                text="Chế độ xem: chỉ tài khoản Hội đồng duyệt mới có thể ra quyết định.",
                bg=MAU_NEN,
                fg=MAU_CANH_BAO,
                font=FONT_NHO,
                anchor="w",
            ).grid(row=2, column=0, sticky="ew", pady=(3, 0))

    def _tao_kpi(self):
        khung = tk.Frame(self, bg=MAU_NEN)
        khung.grid(row=1, column=0, sticky="ew", pady=(0, KHOANG))

        for cot in range(4):
            khung.columnconfigure(cot, weight=1, uniform="kpi_duyet")

        self.var_kpi = {
            "cho_duyet": tk.StringVar(value="0"),
            "du_bi": tk.StringVar(value="0"),
            "cho_xet": tk.StringVar(value="0"),
            "da_duyet": tk.StringVar(value="0"),
        }

        self.var_nhan_kpi = tk.StringVar(
            value="Chọn một hồ sơ để xem đánh giá chi tiết."
        )

        cac_kpi = (
            ("ĐỀ XUẤT CHỜ DUYỆT", "cho_duyet", MAU_CHINH),
            ("HỒ SƠ DỰ BỊ", "du_bi", MAU_CANH_BAO),
            ("CHỜ XẾP HẠNG", "cho_xet", MAU_CHU_PHU),
            ("ĐÃ PHÊ DUYỆT", "da_duyet", MAU_THANH_CONG),
        )

        for cot, (nhan, khoa, mau) in enumerate(cac_kpi):
            the = tao_the(khung)
            the.grid(
                row=0,
                column=cot,
                sticky="nsew",
                padx=(0 if cot == 0 else KHOANG, 0),
            )

            tk.Label(
                the,
                text=nhan,
                bg=MAU_THE,
                fg=MAU_CHU_PHU,
                font=FONT_NHAN_NHO,
                anchor="w",
            ).pack(fill="x", padx=12, pady=(9, 2))

            tk.Label(
                the,
                textvariable=self.var_kpi[khoa],
                bg=MAU_THE,
                fg=mau,
                font=FONT_SO_LON,
                anchor="w",
            ).pack(fill="x", padx=12, pady=(0, 9))

        tk.Label(
            khung,
            textvariable=self.var_nhan_kpi,
            bg=MAU_NEN,
            fg=MAU_CHU_PHU,
            font=FONT_NHO,
            anchor="w",
        ).grid(row=1, column=0, columnspan=4, sticky="ew", pady=(4, 0))

    def _tao_bo_loc(self):
        the = tao_the(self)
        the.grid(row=2, column=0, sticky="ew", pady=(0, KHOANG))

        noi = tk.Frame(the, bg=MAU_THE)
        noi.pack(fill="x", padx=12, pady=9)

        tk.Label(
            noi,
            text="HỌC BỔNG",
            bg=MAU_THE,
            fg=MAU_CHU_PHU,
            font=FONT_NHAN_NHO,
        ).grid(row=0, column=0, sticky="w", padx=(0, 5))

        self.var_hb = tk.StringVar(value=TAT_CA_HB)
        self.cb_hb = ttk.Combobox(
            noi,
            textvariable=self.var_hb,
            state="readonly",
            width=28,
        )
        self.cb_hb.grid(row=0, column=1, sticky="w", padx=(0, KHOANG * 2))

        tk.Label(
            noi,
            text="TRẠNG THÁI",
            bg=MAU_THE,
            fg=MAU_CHU_PHU,
            font=FONT_NHAN_NHO,
        ).grid(row=0, column=2, sticky="w", padx=(0, 5))

        self.var_tt = tk.StringVar(value=TAT_CA_TT)
        self.cb_tt = ttk.Combobox(
            noi,
            textvariable=self.var_tt,
            state="readonly",
            width=22,
            values=(CHO_HOI_DONG, TAT_CA_TT, *HS.CAC_TRANG_THAI),
        )
        self.cb_tt.grid(row=0, column=3, sticky="w", padx=(0, KHOANG * 2))

        self.cb_hb.bind("<<ComboboxSelected>>", lambda _e: self.lam_moi())
        self.cb_tt.bind("<<ComboboxSelected>>", lambda _e: self.hien_thi())

        ttk.Button(
            noi,
            text="Làm mới",
            command=self.lam_moi,
        ).grid(row=0, column=4, padx=(0, KHOANG))

        if self._duoc_xep_hang and self.mo_ho_so:
            ttk.Button(
                noi,
                text="Mở hồ sơ để xếp hạng",
                command=self.mo_ho_so,
            ).grid(row=0, column=5, padx=(0, KHOANG))

        if self._duoc_xuat:
            ttk.Button(
                noi,
                text="Xuất DS đã duyệt",
                command=self.xuat_ket_qua,
            ).grid(row=0, column=6)

    def _tao_bang(self):
        the = tao_the(self)
        the.grid(row=3, column=0, sticky="nsew", pady=(0, KHOANG))

        the.columnconfigure(0, weight=1)
        the.rowconfigure(0, weight=1)

        noi = tk.Frame(the, bg=MAU_THE)
        noi.grid(row=0, column=0, sticky="nsew", padx=1, pady=1)

        self.bang = tao_bang(noi, CAC_COT, chieu_cao=8)

        for tt, mau in MAU_TT.items():
            self.bang.tag_configure(tt, foreground=mau)

        self.bang.bind("<<TreeviewSelect>>", lambda _e: self._chon_ho_so())
        self.bang.bind("<Double-1>", self._xu_ly_nhan_doi)

    def _tao_chi_tiet(self):
        the = tao_the(self)
        the.grid(row=4, column=0, sticky="ew")

        the.columnconfigure(0, weight=1)
        the.columnconfigure(1, weight=0)

        noi = tk.Frame(the, bg=MAU_THE)
        noi.grid(row=0, column=0, sticky="nsew", padx=14, pady=10)
        noi.columnconfigure(0, weight=1)

        tk.Label(
            noi,
            text="ĐÁNH GIÁ HỒ SƠ ĐANG CHỌN",
            bg=MAU_THE,
            fg=MAU_CHU_PHU,
            font=FONT_NHAN_NHO,
            anchor="w",
        ).grid(row=0, column=0, sticky="ew")

        self.txt_chi_tiet = tk.Text(
            noi,
            height=6,
            wrap="word",
            bd=0,
            relief="flat",
            font=FONT_NHO,
            bg=MAU_THE,
            fg=MAU_CHU,
        )
        self.txt_chi_tiet.grid(
            row=1,
            column=0,
            sticky="nsew",
            pady=(4, 0),
        )
        self.txt_chi_tiet.configure(state="disabled")

        do = tk.Frame(the, bg=MAU_THE)
        do.grid(row=0, column=1, sticky="ns", padx=(0, 14), pady=10)

        tk.Label(
            do,
            text="ĐIỂM TỔNG /100",
            bg=MAU_THE,
            fg=MAU_CHU_PHU,
            font=FONT_NHAN_NHO,
        ).grid(row=0, column=0, sticky="w")

        self.var_diem = tk.StringVar(value="—")

        tk.Label(
            do,
            textvariable=self.var_diem,
            bg=MAU_THE,
            fg=MAU_CHINH,
            font=FONT_TIEU_DE_THE,
        ).grid(row=1, column=0, sticky="w")

        self.meter = ScoreMeter(
            do,
            toi_da=100.0,
            nen=MAU_THE,
            width=190,
            height=18,
        )
        self.meter.grid(row=2, column=0, sticky="ew", pady=(2, 8))

        self.nut_duyet = ttk.Button(
            do,
            text="Phê duyệt hồ sơ",
            style="Chinh.TButton",
            command=self.phe_duyet,
        )
        self.nut_duyet.grid(row=3, column=0, sticky="ew", pady=(0, 5))

        self.nut_tu_choi = ttk.Button(
            do,
            text="Từ chối hồ sơ",
            style="Xoa.TButton",
            command=self.tu_choi,
        )
        self.nut_tu_choi.grid(row=4, column=0, sticky="ew", pady=(0, 5))

        self.nut_ly_do = ttk.Button(
            do,
            text="Xem chi tiết hồ sơ",
            command=self.mo_cua_so_ly_do,
        )
        self.nut_ly_do.grid(row=5, column=0, sticky="ew")

        if not self._duoc_duyet:
            self.nut_duyet.state(["disabled"])
            self.nut_tu_choi.state(["disabled"])

    def lam_moi(self):
        ok_hb, _ = thuc_hien(self, self.ql_hb.doc_du_lieu)
        if not ok_hb:
            return

        ok_hs, _ = thuc_hien(self, self.xet.doc_du_lieu)
        if not ok_hs:
            return

        hien_tai = self.var_hb.get()
        self._ma_hb_theo_nhan = {TAT_CA_HB: None}

        for hb in self.ql_hb.danh_sach:
            self._ma_hb_theo_nhan[
                f"{hb.ma_hoc_bong} - {hb.ten_hoc_bong}"
            ] = hb.ma_hoc_bong

        self.cb_hb.configure(values=list(self._ma_hb_theo_nhan))
        self.var_hb.set(
            hien_tai if hien_tai in self._ma_hb_theo_nhan else TAT_CA_HB
        )

        self.hien_thi()

    def hien_thi(self):
        cu = dong_dang_chon(self.bang)

        ok, ds = thuc_hien(
            self,
            self.xet.ho_so_hien_thi,
            self.tai_khoan,
        )
        if not ok:
            return

        ma_hb = self._ma_hb_theo_nhan.get(self.var_hb.get())
        trang_thai = self.var_tt.get()

        if ma_hb:
            ds = [hs for hs in ds if hs.ma_hb == ma_hb]

        if trang_thai == CHO_HOI_DONG:
            ds = [
                hs for hs in ds
                if hs.trang_thai in (HS.DE_XUAT, HS.DU_BI)
            ]
        elif trang_thai != TAT_CA_TT:
            ds = [hs for hs in ds if hs.trang_thai == trang_thai]

        ds.sort(
            key=lambda hs: (
                hs.ma_hb,
                hs.trang_thai != HS.DE_XUAT,
                _thu_hang(hs),
                -(hs.diem_xet or 0),
                hs.ma_sv,
            )
        )

        self._cac_hang = {
            hs.ma_ho_so: hs for hs in ds
        }

        self.bang.delete(*self.bang.get_children())

        for hs in ds:
            sv = self.ql_sv.lay_theo_ma(hs.ma_sv)
            hb = self.ql_hb.tim_hoc_bong(hs.ma_hb)
            hang = _thu_hang(hs)

            self.bang.insert(
                "",
                "end",
                iid=hs.ma_ho_so,
                tags=(hs.trang_thai,),
                values=(
                    hs.ma_ho_so,
                    hs.ma_sv,
                    sv.ho_ten if sv else "—",
                    hb.ten_hoc_bong if hb else hs.ma_hb,
                    f"{hs.diem_xet:.2f}" if hs.diem_xet is not None else "—",
                    str(hang) if hang < 10 ** 6 else "—",
                    hs.trang_thai,
                    _rut_gon(_ghi_chu_hien_thi(hs)),
                ),
            )

        self._cap_nhat_kpi(ds, ma_hb)

        if cu and self.bang.exists(cu):
            self.bang.selection_set(cu)
        elif self.bang.get_children():
            self.bang.selection_set(self.bang.get_children()[0])
        else:
            self._hien_chi_tiet(None)

        self._cap_nhat_nut()

    def _cap_nhat_kpi(self, ds_hien_thi, ma_hb):
        ds = [
            hs for hs in self.xet.ho_so_hien_thi(self.tai_khoan)
            if not ma_hb or hs.ma_hb == ma_hb
        ]

        de_xuat = sum(hs.trang_thai == HS.DE_XUAT for hs in ds)
        du_bi = sum(hs.trang_thai == HS.DU_BI for hs in ds)
        cho_xet = sum(hs.trang_thai == HS.CHO_XET for hs in ds)

        da_duyet = [
            hs for hs in ds
            if hs.trang_thai == HS.DA_DUYET
        ]

        self.var_kpi["cho_duyet"].set(str(de_xuat))
        self.var_kpi["du_bi"].set(str(du_bi))
        self.var_kpi["cho_xet"].set(str(cho_xet))
        self.var_kpi["da_duyet"].set(str(len(da_duyet)))

        tong = len(ds_hien_thi)

        self.var_nhan_kpi.set(
            f"{tong} hồ sơ trong bộ lọc  •  "
            f"Kinh phí đã duyệt: "
            f"{sum(hs.gia_tri for hs in da_duyet):,.0f} VNĐ"
        )

    def _chon_ho_so(self):
        ma = dong_dang_chon(self.bang)
        hs = self._cac_hang.get(ma)

        self._hien_chi_tiet(hs)
        self._cap_nhat_nut()

    def _hien_chi_tiet(self, hs):
        if hs is None:
            noi_dung = (
                "Chưa có hồ sơ phù hợp bộ lọc. "
                "Nếu hồ sơ còn ở trạng thái Chờ xét, "
                "cán bộ CTSV cần chạy Lọc & xếp hạng "
                "sau khi học bổng đóng."
            )

            self.var_diem.set("—")
            self.meter.dat_gia_tri(None)

        else:
            sv = self.ql_sv.lay_theo_ma(hs.ma_sv)
            hb = self.ql_hb.tim_hoc_bong(hs.ma_hb)

            thanh_phan = " · ".join(
                f"{ten}: {diem:.2f}"
                for ten, diem in (hs.chi_tiet_diem or {}).items()
            ) or "Chưa có điểm thành phần; cần chạy xếp hạng."

            ghi_chu_quy_trinh = ""

            if hs.trang_thai == HS.CHO_XET:
                trang_thai_hb = (
                    hb.trang_thai_xet()
                    if hb else "không tìm thấy học bổng"
                )

                if trang_thai_hb == "Đã đóng":
                    ghi_chu_quy_trinh = (
                        "\nBước tiếp theo: cán bộ CTSV chạy "
                        "Lọc & xếp hạng trong trang Hồ sơ học bổng."
                    )
                else:
                    ghi_chu_quy_trinh = (
                        f"\nHồ sơ chưa được xếp hạng; "
                        f"học bổng hiện {trang_thai_hb}. "
                        "Hệ thống chỉ cho xếp hạng sau khi học bổng đóng."
                    )

            nguoi = (
                f"Đề xuất bởi: {hs.nguoi_de_xuat or '—'}"
                f"  |  Quyết định bởi: {hs.nguoi_duyet or 'Chưa có'}"
            )

            noi_dung = (
                f"Hồ sơ {hs.ma_ho_so}  •  "
                f"{sv.ho_ten if sv else 'Không tìm thấy sinh viên'} "
                f"({hs.ma_sv})  •  "
                f"{hb.ten_hoc_bong if hb else hs.ma_hb}\n"
                f"Trạng thái: {hs.trang_thai}  •  "
                f"Giá trị suất: {hs.gia_tri:,.0f} VNĐ  •  "
                f"Thứ hạng: "
                f"{_thu_hang(hs) if _thu_hang(hs) < 10 ** 6 else '—'}\n"
                f"Điểm thành phần: {thanh_phan}\n"
                f"Minh chứng tham chiếu: {hs.minh_chung or 'Chưa khai báo'}"
                f"{f'  (+{len(hs.tep_minh_chung)} tệp đính kèm)' if hs.tep_minh_chung else ''}\n"
                f"Lý do đăng ký: {hs.ly_do or '—'}\n"
                f"Kết quả/ghi chú: {hs.ghi_chu or '—'}\n"
                f"{nguoi}{ghi_chu_quy_trinh}"
            )

            if hs.diem_xet is None:
                self.var_diem.set("—")
                self.meter.dat_gia_tri(None)
            else:
                self.var_diem.set(f"{hs.diem_xet:.2f}")
                self.meter.dat_gia_tri(hs.diem_xet)

        self.txt_chi_tiet.configure(state="normal")
        self.txt_chi_tiet.delete("1.0", "end")
        self.txt_chi_tiet.insert("1.0", noi_dung)
        self.txt_chi_tiet.configure(state="disabled")

    def _ho_so_dang_chon(self):
        ma = dong_dang_chon(self.bang)

        if ma:
            return self.xet.tim_ho_so(ma)

        return None

    def _cap_nhat_nut(self):
        hs = self._cac_hang.get(dong_dang_chon(self.bang))

        if self._duoc_duyet:
            self.nut_duyet.state(
                ["!disabled"]
                if hs and hs.trang_thai == HS.DE_XUAT
                else ["disabled"]
            )

            self.nut_tu_choi.state(
                ["!disabled"]
                if hs and hs.trang_thai in (HS.DE_XUAT, HS.DU_BI)
                else ["disabled"]
            )

        self.nut_ly_do.state(
            ["!disabled"] if hs else ["disabled"]
        )

    # ==========================================================
    # CỬA SỔ CHI TIẾT HỒ SƠ
    # ==========================================================

    def _xu_ly_nhan_doi(self, event):
        """Chọn đúng dòng được nhấn đúp rồi mở cửa sổ chi tiết."""
        ma_dong = self.bang.identify_row(event.y)

        if not ma_dong:
            return

        self.bang.selection_set(ma_dong)
        self.bang.focus(ma_dong)
        self._chon_ho_so()
        self.mo_cua_so_ly_do()

    def _tao_the_chi_tiet(self, parent, tieu_de, hang, cot=0):
        """Tạo một thẻ nội dung trong cửa sổ chi tiết."""
        the = tao_the(parent)
        the.grid(
            row=hang,
            column=cot,
            sticky="nsew",
            padx=6,
            pady=6,
        )

        noi = tk.Frame(the, bg=MAU_THE)
        noi.pack(fill="both", expand=True, padx=15, pady=13)

        tk.Label(
            noi,
            text=tieu_de.upper(),
            bg=MAU_THE,
            fg=MAU_CHU_PHU,
            font=FONT_NHAN_NHO,
            anchor="w",
        ).pack(fill="x", pady=(0, 10))

        return noi

    def _tao_dong_thong_tin(self, parent, nhan, gia_tri, mau=None):
        """Hiển thị một dòng thông tin gồm nhãn và nội dung."""
        dong = tk.Frame(parent, bg=MAU_THE)
        dong.pack(fill="x", pady=4)

        tk.Label(
            dong,
            text=nhan,
            bg=MAU_THE,
            fg=MAU_CHU_PHU,
            font=FONT_NHO,
            anchor="w",
            width=22,
        ).pack(side="left", anchor="nw")

        tk.Label(
            dong,
            text=str(gia_tri or "—"),
            bg=MAU_THE,
            fg=mau or MAU_CHU,
            font=FONT_DAM_NHO,
            anchor="w",
            justify="left",
            wraplength=650,
        ).pack(side="left", fill="x", expand=True, anchor="w")

    def _tao_noi_dung_dai(self, parent, nhan, noi_dung):
        """Hiển thị phần nội dung dài có thể đọc và cuộn."""
        khung = tk.Frame(parent, bg=MAU_THE)
        khung.pack(fill="x", pady=5)

        tk.Label(
            khung,
            text=nhan,
            bg=MAU_THE,
            fg=MAU_CHU_PHU,
            font=FONT_NHO,
            anchor="w",
        ).pack(fill="x", pady=(0, 5))

        txt = tk.Text(
            khung,
            height=4,
            wrap="word",
            font=FONT,
            bg=MAU_NEN,
            fg=MAU_CHU,
            relief="flat",
            bd=0,
            padx=10,
            pady=8,
        )
        txt.pack(fill="x")

        txt.insert("1.0", noi_dung or "Chưa có thông tin.")
        txt.configure(state="disabled")

    def mo_cua_so_ly_do(self):
        """Mở cửa sổ riêng để xem toàn bộ thông tin hồ sơ."""
        hs = self._ho_so_dang_chon()

        if hs is None:
            messagebox.showinfo(
                "Chưa chọn hồ sơ",
                "Hãy chọn một dòng trên bảng trước khi xem chi tiết.",
                parent=self,
            )
            return

        sv = self.ql_sv.lay_theo_ma(hs.ma_sv)
        hb = self.ql_hb.tim_hoc_bong(hs.ma_hb)
        hang = _thu_hang(hs)

        win = tk.Toplevel(self)
        win.title(f"Chi tiết hồ sơ học bổng - {hs.ma_ho_so}")
        win.configure(bg=MAU_NEN)
        win.transient(self.winfo_toplevel())
        win.geometry("1000x760")
        win.minsize(760, 560)

        # Căn giữa cửa sổ theo màn hình.
        win.update_idletasks()
        rong = 1000
        cao = 760
        x = (win.winfo_screenwidth() - rong) // 2
        y = (win.winfo_screenheight() - cao) // 2
        win.geometry(f"{rong}x{cao}+{x}+{y}")

        khung_chinh = tk.Frame(win, bg=MAU_NEN)
        khung_chinh.pack(fill="both", expand=True, padx=18, pady=15)

        khung_chinh.columnconfigure(0, weight=1)
        khung_chinh.rowconfigure(1, weight=1)

        # Phần tiêu đề cửa sổ.
        khung_dau = tk.Frame(khung_chinh, bg=MAU_NEN)
        khung_dau.grid(row=0, column=0, sticky="ew", pady=(0, 12))
        khung_dau.columnconfigure(0, weight=1)

        tk.Label(
            khung_dau,
            text="CHI TIẾT HỒ SƠ HỌC BỔNG",
            bg=MAU_NEN,
            fg=MAU_CHU,
            font=FONT_TIEU_DE,
            anchor="w",
        ).grid(row=0, column=0, sticky="ew")

        tk.Label(
            khung_dau,
            text=f"Mã hồ sơ: {hs.ma_ho_so}",
            bg=MAU_NEN,
            fg=MAU_CHU_PHU,
            font=FONT_NHO,
            anchor="w",
        ).grid(row=1, column=0, sticky="ew", pady=(4, 0))

        mau_trang_thai = MAU_TT.get(hs.trang_thai, MAU_CHU)

        tk.Label(
            khung_dau,
            text=f"●  {hs.trang_thai}",
            bg=MAU_NEN,
            fg=mau_trang_thai,
            font=FONT_DAM_NHO,
        ).grid(row=0, column=1, rowspan=2, padx=12)

        # Khu vực cuộn nội dung.
        khung_cuon = tk.Frame(khung_chinh, bg=MAU_NEN)
        khung_cuon.grid(row=1, column=0, sticky="nsew")
        khung_cuon.columnconfigure(0, weight=1)
        khung_cuon.rowconfigure(0, weight=1)

        canvas = tk.Canvas(
            khung_cuon,
            bg=MAU_NEN,
            highlightthickness=0,
        )

        thanh_cuon = ttk.Scrollbar(
            khung_cuon,
            orient="vertical",
            command=canvas.yview,
        )

        canvas.configure(yscrollcommand=thanh_cuon.set)

        canvas.grid(row=0, column=0, sticky="nsew")
        thanh_cuon.grid(row=0, column=1, sticky="ns")

        noi_dung = tk.Frame(canvas, bg=MAU_NEN)
        noi_dung.columnconfigure(0, weight=1)

        cua_so_noi_dung = canvas.create_window(
            (0, 0),
            window=noi_dung,
            anchor="nw",
        )

        def cap_nhat_vung_cuon(_event=None):
            canvas.configure(scrollregion=canvas.bbox("all"))

        def cap_nhat_chieu_rong(event):
            canvas.itemconfigure(
                cua_so_noi_dung,
                width=event.width,
            )

        noi_dung.bind("<Configure>", cap_nhat_vung_cuon)
        canvas.bind("<Configure>", cap_nhat_chieu_rong)

        # 01. Thông tin sinh viên.
        the_sv = self._tao_the_chi_tiet(
            noi_dung,
            "01. Thông tin sinh viên",
            0,
        )

        self._tao_dong_thong_tin(
            the_sv,
            "Mã sinh viên",
            hs.ma_sv,
        )

        self._tao_dong_thong_tin(
            the_sv,
            "Họ và tên",
            sv.ho_ten if sv else "Không tìm thấy sinh viên",
        )

        self._tao_dong_thong_tin(
            the_sv,
            "Mã hồ sơ",
            hs.ma_ho_so,
        )

        # 02. Thông tin học bổng.
        the_hb = self._tao_the_chi_tiet(
            noi_dung,
            "02. Thông tin học bổng",
            1,
        )

        self._tao_dong_thong_tin(
            the_hb,
            "Mã học bổng",
            hs.ma_hb,
        )

        self._tao_dong_thong_tin(
            the_hb,
            "Tên học bổng",
            hb.ten_hoc_bong if hb else hs.ma_hb,
        )

        self._tao_dong_thong_tin(
            the_hb,
            "Giá trị suất học bổng",
            f"{hs.gia_tri:,.0f} VNĐ",
        )

        # 03. Kết quả đánh giá.
        the_diem = self._tao_the_chi_tiet(
            noi_dung,
            "03. Kết quả đánh giá",
            2,
        )

        diem = (
            f"{hs.diem_xet:.2f}/100"
            if hs.diem_xet is not None
            else "Chưa có điểm"
        )

        self._tao_dong_thong_tin(
            the_diem,
            "Điểm xét tuyển",
            diem,
            MAU_CHINH,
        )

        self._tao_dong_thong_tin(
            the_diem,
            "Thứ hạng",
            hang if hang < 10 ** 6 else "Chưa xếp hạng",
        )

        tk_score = tk.Frame(the_diem, bg=MAU_THE)
        tk_score.pack(fill="x", pady=(8, 4))

        if hs.diem_xet is not None:
            meter_chi_tiet = ScoreMeter(
                tk_score,
                toi_da=100.0,
                nen=MAU_THE,
                width=350,
                height=20,
            )
            meter_chi_tiet.pack(anchor="w")
            meter_chi_tiet.dat_gia_tri(hs.diem_xet)

        thanh_phan = "\n".join(
            f"• {ten}: {diem_tp:.2f}"
            for ten, diem_tp in (hs.chi_tiet_diem or {}).items()
        )

        self._tao_noi_dung_dai(
            the_diem,
            "Điểm thành phần",
            thanh_phan or "Chưa có điểm thành phần.",
        )

        # 04. Nội dung hồ sơ.
        the_hoso = self._tao_the_chi_tiet(
            noi_dung,
            "04. Nội dung hồ sơ",
            3,
        )

        self._tao_noi_dung_dai(
            the_hoso,
            "Lý do đăng ký",
            hs.ly_do or "Chưa có lý do đăng ký.",
        )

        self._tao_noi_dung_dai(
            the_hoso,
            "Minh chứng",
            hs.minh_chung or "Chưa khai báo minh chứng.",
        )

        tao_danh_sach_tep(
            the_hoso, hs.tep_minh_chung,
            MAU_THE, MAU_CHU, MAU_CHU_PHU, FONT, FONT_NHO,
        )

        # 05. Kết quả và lý do xử lý.
        the_ketqua = self._tao_the_chi_tiet(
            noi_dung,
            "05. Kết quả và ghi chú xử lý",
            4,
        )

        if hs.trang_thai == HS.TU_CHOI:
            noi_dung_ly_do = (
                hs.ghi_chu
                or hs.ly_do
                or "Chưa ghi lý do từ chối cụ thể."
            )
        elif hs.trang_thai == HS.KHONG_DAT:
            noi_dung_ly_do = (
                hs.ghi_chu or "Hồ sơ không đạt điều kiện xét."
            )
        else:
            noi_dung_ly_do = hs.ghi_chu or "Chưa có ghi chú xử lý."

        self._tao_noi_dung_dai(
            the_ketqua,
            "Lý do / kết quả xét duyệt",
            noi_dung_ly_do,
        )

        # 06. Thông tin xử lý.
        the_xuly = self._tao_the_chi_tiet(
            noi_dung,
            "06. Thông tin xử lý hồ sơ",
            5,
        )

        self._tao_dong_thong_tin(
            the_xuly,
            "Người đề xuất",
            hs.nguoi_de_xuat or "—",
        )

        self._tao_dong_thong_tin(
            the_xuly,
            "Người phê duyệt",
            hs.nguoi_duyet or "Chưa có quyết định",
        )

        self._tao_dong_thong_tin(
            the_xuly,
            "Trạng thái hiện tại",
            hs.trang_thai,
            mau_trang_thai,
        )

        # Nút đóng cửa sổ.
        khung_cuoi = tk.Frame(khung_chinh, bg=MAU_NEN)
        khung_cuoi.grid(row=2, column=0, sticky="e", pady=(12, 0))

        ttk.Button(
            khung_cuoi,
            text="Đóng cửa sổ",
            command=win.destroy,
        ).pack(side="right")

        win.bind("<Escape>", lambda _e: win.destroy())
        win.bind(
            "<MouseWheel>",
            lambda e: canvas.yview_scroll(
                int(-1 * (e.delta / 120)),
                "units",
            ),
        )

        win.focus_set()

    # ==========================================================
    # PHÊ DUYỆT VÀ TỪ CHỐI
    # ==========================================================

    def phe_duyet(self):
        hs = self._ho_so_dang_chon()

        if hs is None or hs.trang_thai != HS.DE_XUAT:
            return

        sv = self.ql_sv.lay_theo_ma(hs.ma_sv)

        if not messagebox.askyesno(
            "Xác nhận phê duyệt",
            f"Phê duyệt hồ sơ {hs.ma_ho_so} "
            f"của {sv.ho_ten if sv else hs.ma_sv}?\n"
            f"Giá trị suất học bổng: {hs.gia_tri:,.0f} VNĐ.",
            parent=self,
        ):
            return

        ok, _ = thuc_hien(
            self,
            self.xet.phe_duyet,
            self.tai_khoan,
            hs.ma_ho_so,
        )

        if ok:
            self.lam_moi()

    def tu_choi(self):
        hs = self._ho_so_dang_chon()

        if hs is None or hs.trang_thai not in (HS.DE_XUAT, HS.DU_BI):
            return

        ly_do = simpledialog.askstring(
            "Từ chối hồ sơ",
            f"Nhập lý do từ chối hồ sơ {hs.ma_ho_so}:",
            parent=self,
        )

        if ly_do is None:
            return

        dang_de_xuat = hs.trang_thai == HS.DE_XUAT

        ok, _ = thuc_hien(
            self,
            self.xet.tu_choi,
            self.tai_khoan,
            hs.ma_ho_so,
            ly_do,
        )

        if ok:
            if dang_de_xuat:
                messagebox.showinfo(
                    "Đã từ chối",
                    "Đã lưu lý do từ chối. "
                    "Nếu có hồ sơ dự bị, hồ sơ đứng đầu "
                    "đã được chuyển lên Đề xuất.",
                    parent=self,
                )

            self.lam_moi()

    def xuat_ket_qua(self):
        ma_hb = self._ma_hb_theo_nhan.get(self.var_hb.get())

        duong_dan = filedialog.asksaveasfilename(
            parent=self,
            title="Xuất danh sách đã được phê duyệt",
            defaultextension=".csv",
            initialfile="danh_sach_trung_tuyen.csv",
            filetypes=[("CSV (mở bằng Excel)", "*.csv")],
        )

        if not duong_dan:
            return

        ok, so_dong = thuc_hien(
            self,
            xuat_danh_sach_trung_tuyen,
            self.tai_khoan,
            self.xet.danh_sach_ho_so,
            self.ql_sv,
            self.ql_hb,
            duong_dan,
            ma_hb,
        )

        if ok:
            messagebox.showinfo(
                "Đã xuất danh sách",
                f"Đã xuất {so_dong} hồ sơ đã được phê duyệt.",
                parent=self,
            )
