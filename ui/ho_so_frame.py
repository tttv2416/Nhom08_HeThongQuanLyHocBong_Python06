
"""Module ui/ho_so_frame.py
Trang Hồ sơ & xét duyệt.
Sinh viên chỉ thấy hồ sơ của mình theo phân quyền hệ thống.
Nhấn đúp vào hồ sơ để xem cửa sổ thông tin chi tiết.
"""

import os
import tkinter as tk
from collections import Counter
from tkinter import filedialog, messagebox, simpledialog, ttk

from models.ho_so_hoc_bong import HoSoHocBong as HS
from models.tai_khoan import SINH_VIEN
from services.phan_quyen import co_quyen
from services.xuat_ket_qua_hoc_bong import xuat_danh_sach_trung_tuyen
from ui.style_chung import cai_dat_style
from ui.theme import (
    FONT, FONT_DAM_NHO, FONT_NHO, FONT_NHAN_NHO, FONT_TIEU_DE,
    KHOANG, MAU_CANH_BAO, MAU_CHINH, MAU_CHU, MAU_CHU_PHU,
    MAU_NEN, MAU_NGUY_HIEM, MAU_THANH_CONG, MAU_THE, tao_the,
)
from services.luu_minh_chung import DUOI_HOP_LE, TOI_DA_TEP
from ui.tien_ich import dong_dang_chon, so_thuc, tao_bang, tao_danh_sach_tep, thuc_hien


TAT_CA_HB = "Tất cả học bổng"
TAT_CA_TT = "Tất cả trạng thái"

CAC_COT = (
    ("ma_ho_so", "Mã hồ sơ", 80),
    ("ma_sv", "Mã SV", 90),
    ("ho_ten", "Họ và tên", 170),
    ("ma_hb", "Học bổng", 80),
    ("gpa", "GPA", 55),
    ("drl", "ĐRL", 55),
    ("mon", "Môn thấp nhất", 95),
    ("diem_xet", "Điểm xét/100", 90),
    ("trang_thai", "Trạng thái", 90),
    ("ghi_chu", "Ghi chú / kết quả xét", 230),
    ("nguoi", "Đề xuất / Duyệt", 160),
    ("ly_do", "Lý do đăng ký", 200),
    ("minh_chung", "Minh chứng", 170),
)

MAU_TT = {
    HS.DA_DUYET: MAU_THANH_CONG,
    HS.DE_XUAT: MAU_CHINH,
    HS.DU_BI: MAU_CANH_BAO,
    HS.KHONG_DAT: MAU_CHU_PHU,
    HS.TU_CHOI: MAU_NGUY_HIEM,
}

THU_TU = {
    HS.DA_DUYET: 0,
    HS.DE_XUAT: 1,
    HS.DU_BI: 2,
    HS.CHO_XET: 3,
    HS.KHONG_DAT: 4,
    HS.TU_CHOI: 5,
}


def _hang(h):
    try:
        return (
            int(h.ghi_chu.split("·", 1)[0].split()[1])
            if h.ghi_chu.startswith("Hạng")
            else 10 ** 6
        )
    except (IndexError, ValueError, AttributeError):
        return 10 ** 6


def _ten_vai_tro(vai_tro):
    """Chuyển mã vai trò thành tên hiển thị."""
    cac_vai_tro = {
        "quan_tri": "Quản trị viên",
        "can_bo_ctsv": "Cán bộ CTSV",
        "hoi_dong": "Hội đồng xét duyệt",
        "sinh_vien": "Sinh viên",
    }

    return cac_vai_tro.get(
        vai_tro,
        vai_tro or "Chưa có thông tin",
    )


class HoSoFrame(tk.Frame):
    def __init__(self, master, xet, ql_hb, ql_sv, tai_khoan):
        super().__init__(master, bg=MAU_NEN)

        cai_dat_style(self)

        self.xet = xet
        self.ql_hb = ql_hb
        self.ql_sv = ql_sv
        self.tai_khoan = tai_khoan

        self._nhan_hb = {TAT_CA_HB: None}
        self.nut = {}

        self.columnconfigure(0, weight=1)
        self.rowconfigure(1, weight=1)

        self._tao_thanh_cong_cu()
        self._tao_bang()

        self.var_tom_tat = tk.StringVar()

        tk.Label(
            self,
            textvariable=self.var_tom_tat,
            bg=MAU_NEN,
            fg=MAU_CHU_PHU,
            font=FONT_NHO,
            anchor="w",
        ).grid(
            row=2,
            column=0,
            sticky="ew",
            pady=(KHOANG, 0),
        )

        self.lam_moi()

    # ==========================================================
    # GIAO DIỆN MÀN HÌNH CHÍNH
    # ==========================================================

    def _tao_thanh_cong_cu(self):
        the = tao_the(self)
        the.grid(row=0, column=0, sticky="ew")

        the.columnconfigure(0, weight=1)

        noi = tk.Frame(the, bg=MAU_THE)
        noi.grid(
            row=0,
            column=0,
            sticky="ew",
            padx=18,
            pady=10,
        )

        noi.columnconfigure(2, weight=1)

        self.var_hb = tk.StringVar(value=TAT_CA_HB)
        self.var_tt = tk.StringVar(value=TAT_CA_TT)

        self.cb_hb = ttk.Combobox(
            noi,
            textvariable=self.var_hb,
            state="readonly",
            width=34,
        )
        self.cb_hb.grid(
            row=0,
            column=0,
            padx=(0, KHOANG),
        )

        cb_tt = ttk.Combobox(
            noi,
            textvariable=self.var_tt,
            state="readonly",
            width=18,
            values=[TAT_CA_TT, *HS.CAC_TRANG_THAI],
        )
        cb_tt.grid(
            row=0,
            column=1,
            padx=(0, KHOANG),
        )

        for cb in (self.cb_hb, cb_tt):
            cb.bind(
                "<<ComboboxSelected>>",
                lambda _e: self.hien_thi(),
            )

        khung = tk.Frame(noi, bg=MAU_THE)
        khung.grid(row=0, column=3, sticky="e")

        cac_nut = []

        if co_quyen(self.tai_khoan, "nop_ho_so"):
            cac_nut.append(
                ("nop", "Nộp hồ sơ", "Chinh.TButton", self.nop)
            )

        if co_quyen(self.tai_khoan, "xep_hang"):
            cac_nut.append(
                ("xep_hang", "Lọc & xếp hạng", "Chinh.TButton", self.xep_hang)
            )

        if co_quyen(self.tai_khoan, "phe_duyet"):
            cac_nut.append(
                ("duyet", "Phê duyệt", "Chinh.TButton", self.phe_duyet)
            )
            cac_nut.append(
                ("tu_choi", "Từ chối", "Xoa.TButton", self.tu_choi)
            )

        if co_quyen(self.tai_khoan, "xuat_ket_qua"):
            cac_nut.append(
                ("xuat", "Xuất DS đạt", "TButton", self.xuat_ket_qua)
            )

        cac_nut.append(
            ("lam_moi", "Làm mới", "TButton", self.lam_moi)
        )

        for c, (khoa, nhan, kieu, lenh) in enumerate(cac_nut):
            nut = ttk.Button(
                khung,
                text=nhan,
                style=kieu,
                command=lenh,
            )
            nut.grid(
                row=0,
                column=c,
                padx=(0 if c == 0 else 4, 0),
            )
            self.nut[khoa] = nut

    def _tao_bang(self):
        the = tao_the(self)
        the.grid(
            row=1,
            column=0,
            sticky="nsew",
            pady=(KHOANG, 0),
        )

        the.columnconfigure(0, weight=1)
        the.rowconfigure(0, weight=1)

        noi = tk.Frame(the, bg=MAU_THE)
        noi.grid(
            row=0,
            column=0,
            sticky="nsew",
            padx=1,
            pady=1,
        )

        self.bang = tao_bang(
            noi,
            CAC_COT,
            chieu_cao=12,
        )

        for tt, mau in MAU_TT.items():
            self.bang.tag_configure(
                tt,
                foreground=mau,
            )

        self.bang.bind(
            "<<TreeviewSelect>>",
            lambda _e: self._cap_nhat_nut(),
        )

        self.bang.bind(
            "<Double-1>",
            self._xu_ly_nhan_doi,
        )

    # ==========================================================
    # DỮ LIỆU VÀ BỘ LỌC
    # ==========================================================

    def _nap_loc(self):
        cu = self.var_hb.get()

        self._nhan_hb = {
            TAT_CA_HB: None
        }

        for hb in self.ql_hb.danh_sach:
            self._nhan_hb[
                f"{hb.ma_hoc_bong} - {hb.ten_hoc_bong}"
            ] = hb.ma_hoc_bong

        self.cb_hb.configure(
            values=list(self._nhan_hb)
        )

        if cu not in self._nhan_hb:
            self.var_hb.set(TAT_CA_HB)

    def lam_moi(self):
        ok_hb, _ = thuc_hien(
            self,
            self.ql_hb.doc_du_lieu,
        )

        if not ok_hb:
            return

        ok_hs, _ = thuc_hien(
            self,
            self.xet.doc_du_lieu,
        )

        if not ok_hs:
            return

        self._nap_loc()
        self.hien_thi()

    def hien_thi(self):
        ok, ds = thuc_hien(
            self,
            self.xet.ho_so_hien_thi,
            self.tai_khoan,
        )

        if not ok:
            return

        ma_hb = self._nhan_hb.get(self.var_hb.get())
        tt = self.var_tt.get()

        if ma_hb:
            ds = [
                h for h in ds
                if h.ma_hb == ma_hb
            ]

        if tt != TAT_CA_TT:
            ds = [
                h for h in ds
                if h.trang_thai == tt
            ]

        ds.sort(
            key=lambda h: (
                h.ma_hb,
                THU_TU[h.trang_thai],
                _hang(h),
                h.ma_ho_so,
            )
        )

        cu = dong_dang_chon(self.bang)

        self.bang.delete(
            *self.bang.get_children()
        )

        for h in ds:
            sv = self.ql_sv.lay_theo_ma(h.ma_sv)

            nguoi = " · ".join(
                p for p in (
                    f"ĐX: {h.nguoi_de_xuat}" if h.nguoi_de_xuat else "",
                    f"Duyệt: {h.nguoi_duyet_ho_ten}"
                    if getattr(h, "nguoi_duyet_ho_ten", "") else "",
                )
                if p
            )

            self.bang.insert(
                "",
                "end",
                iid=h.ma_ho_so,
                tags=(h.trang_thai,),
                values=(
                    h.ma_ho_so,
                    h.ma_sv,
                    sv.ho_ten if sv else "—",
                    h.ma_hb,
                    f"{h.gpa:.2f}",
                    f"{h.diem_ren_luyen:g}",
                    f"{h.diem_mon_thap_nhat:g}",
                    f"{h.diem_xet:.2f}" if h.diem_xet is not None else "—",
                    h.trang_thai,
                    h.ghi_chu,
                    nguoi or "—",
                    h.ly_do,
                    " ".join(p for p in (
                        h.minh_chung,
                        f"[{len(h.tep_minh_chung)} tệp]" if h.tep_minh_chung else "",
                    ) if p) or "—",
                ),
            )

        if cu and self.bang.exists(cu):
            self.bang.selection_set(cu)

        self._cap_nhat_nut()

        dem = Counter(
            h.trang_thai for h in ds
        )

        text = (
            f"{len(ds)} hồ sơ"
            + "".join(
                f"   •   {t}: {dem[t]}"
                for t in HS.CAC_TRANG_THAI
                if dem[t]
            )
        )

        hb = (
            self.ql_hb.tim_hoc_bong(ma_hb)
            if ma_hb else None
        )

        if hb:
            da_duyet = sum(
                h.trang_thai == HS.DA_DUYET
                for h in self.xet.ho_so_cua_hoc_bong(ma_hb)
            )

            text += (
                f"   |   Suất đã duyệt: {da_duyet}/{hb.so_suat}"
                f"   |   Học bổng: {hb.trang_thai_xet()}"
            )

        self.var_tom_tat.set(text)

    def _hs_dang_chon(self):
        ma = dong_dang_chon(self.bang)

        if not ma:
            return None

        ok, hs = thuc_hien(
            self,
            self.xet.tim_ho_so,
            ma,
        )

        return hs if ok else None

    def _cap_nhat_nut(self):
        hs = None
        ma = dong_dang_chon(self.bang)

        if ma:
            try:
                hs = self.xet.tim_ho_so(ma)
            except ValueError:
                hs = None

        if "duyet" in self.nut:
            self.nut["duyet"].state(
                ["!disabled"]
                if hs and hs.trang_thai == HS.DE_XUAT
                else ["disabled"]
            )

        if "tu_choi" in self.nut:
            self.nut["tu_choi"].state(
                ["!disabled"]
                if hs and hs.trang_thai in (HS.DE_XUAT, HS.DU_BI)
                else ["disabled"]
            )

    # ==========================================================
    # CỬA SỔ CHI TIẾT HỒ SƠ
    # ==========================================================

    def _xu_ly_nhan_doi(self, event):
        ma_dong = self.bang.identify_row(event.y)

        if not ma_dong:
            return

        self.bang.selection_set(ma_dong)
        self.bang.focus(ma_dong)
        self._mo_cua_so_chi_tiet(ma_dong)

    def _tao_the_chi_tiet(self, parent, tieu_de, hang):
        the = tao_the(parent)

        the.grid(
            row=hang,
            column=0,
            sticky="ew",
            pady=6,
        )

        noi = tk.Frame(the, bg=MAU_THE)
        noi.pack(
            fill="both",
            expand=True,
            padx=16,
            pady=13,
        )

        tk.Label(
            noi,
            text=tieu_de.upper(),
            bg=MAU_THE,
            fg=MAU_CHU_PHU,
            font=FONT_NHAN_NHO,
            anchor="w",
        ).pack(
            fill="x",
            pady=(0, 9),
        )

        return noi

    def _tao_dong_thong_tin(self, parent, nhan, gia_tri, mau=None):
        dong = tk.Frame(parent, bg=MAU_THE)
        dong.pack(
            fill="x",
            pady=4,
        )

        tk.Label(
            dong,
            text=nhan,
            bg=MAU_THE,
            fg=MAU_CHU_PHU,
            font=FONT_NHO,
            width=23,
            anchor="w",
        ).pack(
            side="left",
            anchor="nw",
        )

        tk.Label(
            dong,
            text=str(gia_tri if gia_tri not in (None, "") else "—"),
            bg=MAU_THE,
            fg=mau or MAU_CHU,
            font=FONT_DAM_NHO,
            anchor="w",
            justify="left",
            wraplength=680,
        ).pack(
            side="left",
            fill="x",
            expand=True,
            anchor="w",
        )

    def _tao_noi_dung_dai(self, parent, nhan, noi_dung):
        khung = tk.Frame(parent, bg=MAU_THE)
        khung.pack(
            fill="x",
            pady=6,
        )

        tk.Label(
            khung,
            text=nhan,
            bg=MAU_THE,
            fg=MAU_CHU_PHU,
            font=FONT_NHO,
            anchor="w",
        ).pack(
            fill="x",
            pady=(0, 5),
        )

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

        txt.insert(
            "1.0",
            noi_dung or "Chưa có thông tin.",
        )

        txt.configure(state="disabled")

    def _mo_cua_so_chi_tiet(self, ma_ho_so):
        ok, hs = thuc_hien(
            self,
            self.xet.tim_ho_so,
            ma_ho_so,
        )

        if not ok or hs is None:
            return

        sv = self.ql_sv.lay_theo_ma(hs.ma_sv)
        hb = self.ql_hb.tim_hoc_bong(hs.ma_hb)

        win = tk.Toplevel(self)
        win.title(f"Chi tiết hồ sơ - {hs.ma_ho_so}")
        win.configure(bg=MAU_NEN)
        win.transient(self.winfo_toplevel())
        win.geometry("1000x760")
        win.minsize(760, 560)

        cai_dat_style(win)

        win.update_idletasks()

        rong = 1000
        cao = 760

        x = (win.winfo_screenwidth() - rong) // 2
        y = (win.winfo_screenheight() - cao) // 2

        win.geometry(
            f"{rong}x{cao}+{x}+{y}"
        )

        khung_chinh = tk.Frame(
            win,
            bg=MAU_NEN,
        )

        khung_chinh.pack(
            fill="both",
            expand=True,
            padx=18,
            pady=15,
        )

        khung_chinh.columnconfigure(0, weight=1)
        khung_chinh.rowconfigure(1, weight=1)

        khung_dau = tk.Frame(
            khung_chinh,
            bg=MAU_NEN,
        )

        khung_dau.grid(
            row=0,
            column=0,
            sticky="ew",
            pady=(0, 12),
        )

        khung_dau.columnconfigure(0, weight=1)

        tk.Label(
            khung_dau,
            text="CHI TIẾT HỒ SƠ HỌC BỔNG",
            bg=MAU_NEN,
            fg=MAU_CHU,
            font=FONT_TIEU_DE,
            anchor="w",
        ).grid(
            row=0,
            column=0,
            sticky="ew",
        )

        tk.Label(
            khung_dau,
            text=f"Mã hồ sơ: {hs.ma_ho_so}",
            bg=MAU_NEN,
            fg=MAU_CHU_PHU,
            font=FONT_NHO,
            anchor="w",
        ).grid(
            row=1,
            column=0,
            sticky="ew",
            pady=(4, 0),
        )

        mau_trang_thai = MAU_TT.get(
            hs.trang_thai,
            MAU_CHU,
        )

        tk.Label(
            khung_dau,
            text=f"●  {hs.trang_thai}",
            bg=MAU_NEN,
            fg=mau_trang_thai,
            font=FONT_DAM_NHO,
        ).grid(
            row=0,
            column=1,
            rowspan=2,
            padx=12,
        )

        khung_cuon = tk.Frame(
            khung_chinh,
            bg=MAU_NEN,
        )

        khung_cuon.grid(
            row=1,
            column=0,
            sticky="nsew",
        )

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

        canvas.configure(
            yscrollcommand=thanh_cuon.set,
        )

        canvas.grid(
            row=0,
            column=0,
            sticky="nsew",
        )

        thanh_cuon.grid(
            row=0,
            column=1,
            sticky="ns",
        )

        noi_dung = tk.Frame(
            canvas,
            bg=MAU_NEN,
        )

        noi_dung.columnconfigure(0, weight=1)

        cua_so_noi_dung = canvas.create_window(
            (0, 0),
            window=noi_dung,
            anchor="nw",
        )

        def cap_nhat_vung_cuon(_event=None):
            canvas.configure(
                scrollregion=canvas.bbox("all")
            )

        def cap_nhat_chieu_rong(event):
            canvas.itemconfigure(
                cua_so_noi_dung,
                width=event.width,
            )

        noi_dung.bind(
            "<Configure>",
            cap_nhat_vung_cuon,
        )

        canvas.bind(
            "<Configure>",
            cap_nhat_chieu_rong,
        )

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

        # 03. Kết quả học tập và rèn luyện.
        the_diem = self._tao_the_chi_tiet(
            noi_dung,
            "03. Kết quả học tập và rèn luyện",
            2,
        )

        self._tao_dong_thong_tin(
            the_diem,
            "Điểm GPA",
            f"{hs.gpa:.2f}",
        )

        self._tao_dong_thong_tin(
            the_diem,
            "Điểm rèn luyện",
            f"{hs.diem_ren_luyen:g}",
        )

        self._tao_dong_thong_tin(
            the_diem,
            "Điểm môn thấp nhất",
            f"{hs.diem_mon_thap_nhat:g}",
        )

        # 04. Điểm xét tuyển.
        the_xet = self._tao_the_chi_tiet(
            noi_dung,
            "04. Kết quả xét tuyển",
            3,
        )

        diem_xet = (
            f"{hs.diem_xet:.2f}/100"
            if hs.diem_xet is not None
            else "Chưa có điểm xét tuyển"
        )

        self._tao_dong_thong_tin(
            the_xet,
            "Điểm xét tuyển",
            diem_xet,
            MAU_CHINH,
        )

        hang = _hang(hs)

        self._tao_dong_thong_tin(
            the_xet,
            "Thứ hạng",
            hang if hang < 10 ** 6 else "Chưa xếp hạng",
        )

        thanh_phan = "\n".join(
            f"• {ten}: {diem:.2f}"
            for ten, diem in (hs.chi_tiet_diem or {}).items()
        )

        self._tao_noi_dung_dai(
            the_xet,
            "Điểm thành phần",
            thanh_phan or "Chưa có điểm thành phần.",
        )

        # 05. Nội dung đăng ký.
        the_dang_ky = self._tao_the_chi_tiet(
            noi_dung,
            "05. Nội dung đăng ký học bổng",
            4,
        )

        self._tao_noi_dung_dai(
            the_dang_ky,
            "Lý do đăng ký",
            hs.ly_do or "Chưa có lý do đăng ký.",
        )

        self._tao_noi_dung_dai(
            the_dang_ky,
            "Minh chứng",
            hs.minh_chung or "Chưa khai báo minh chứng.",
        )

        tao_danh_sach_tep(
            the_dang_ky, hs.tep_minh_chung,
            MAU_THE, MAU_CHU, MAU_CHU_PHU, FONT, FONT_NHO,
        )

        # 06. Trạng thái và ghi chú.
        the_ket_qua = self._tao_the_chi_tiet(
            noi_dung,
            "06. Trạng thái và kết quả xử lý",
            5,
        )

        self._tao_dong_thong_tin(
            the_ket_qua,
            "Trạng thái hiện tại",
            hs.trang_thai,
            mau_trang_thai,
        )

        self._tao_noi_dung_dai(
            the_ket_qua,
            "Ghi chú / kết quả xét",
            hs.ghi_chu or "Chưa có ghi chú.",
        )

        # 07. Thông tin xử lý hồ sơ.
        the_xu_ly = self._tao_the_chi_tiet(
            noi_dung,
            "07. Thông tin xử lý hồ sơ",
            6,
        )

        self._tao_dong_thong_tin(
            the_xu_ly,
            "Người đề xuất",
            hs.nguoi_de_xuat or "—",
        )

        self._tao_dong_thong_tin(
            the_xu_ly,
            "Người phê duyệt",
            getattr(hs, "nguoi_duyet_ho_ten", "") or "Chưa có quyết định",
        )

        self._tao_dong_thong_tin(
            the_xu_ly,
            "Vai trò người phê duyệt",
            _ten_vai_tro(
                getattr(hs, "nguoi_duyet_vai_tro", "")
            ),
        )

        # Nút đóng cửa sổ.
        khung_cuoi = tk.Frame(
            khung_chinh,
            bg=MAU_NEN,
        )

        khung_cuoi.grid(
            row=2,
            column=0,
            sticky="e",
            pady=(12, 0),
        )

        ttk.Button(
            khung_cuoi,
            text="Đóng cửa sổ",
            command=win.destroy,
        ).pack(side="right")

        win.bind(
            "<Escape>",
            lambda _e: win.destroy(),
        )

        def cuon_bang_chuot(event):
            if event.delta:
                canvas.yview_scroll(
                    int(-1 * (event.delta / 120)),
                    "units",
                )

        canvas.bind(
            "<MouseWheel>",
            cuon_bang_chuot,
        )

        win.focus_set()

    # ==========================================================
    # CÁC THAO TÁC HỒ SƠ
    # ==========================================================

    def nop(self):
        HopThoaiNopHoSo(
            self.winfo_toplevel(),
            self.xet,
            self.ql_hb,
            self.tai_khoan,
            self.lam_moi,
        )

    def _hb_can_xu_ly(self):
        ma_hb = self._nhan_hb.get(
            self.var_hb.get()
        )

        if ma_hb:
            return ma_hb

        hs = self._hs_dang_chon()

        if hs:
            return hs.ma_hb

        messagebox.showwarning(
            "Chưa chọn học bổng",
            "Hãy chọn một học bổng ở ô lọc (hoặc chọn một hồ sơ) trước.",
            parent=self,
        )

        return None

    def xep_hang(self):
        ma_hb = self._hb_can_xu_ly()

        if not ma_hb:
            return

        if not messagebox.askyesno(
            "Lọc & xếp hạng",
            f"Loại hồ sơ không đạt điều kiện, xếp hạng và đề xuất "
            f"theo số suất của {ma_hb}?\n"
            "Có thể chạy lại nếu cần (hồ sơ đã duyệt được giữ nguyên).",
            parent=self,
        ):
            return

        ok, dat = thuc_hien(
            self,
            self.xet.xep_hang,
            self.tai_khoan,
            ma_hb,
        )

        if ok:
            messagebox.showinfo(
                "Hoàn tất",
                f"{len(dat)} hồ sơ đạt điều kiện đã được xếp hạng.\n"
                "Hồ sơ không đạt được đánh dấu kèm lý do.",
                parent=self,
            )

            self.lam_moi()

    def phe_duyet(self):
        hs = self._hs_dang_chon()

        if hs is None:
            messagebox.showwarning(
                "Chưa chọn hồ sơ",
                "Hãy chọn một hồ sơ đang ở trạng thái Đề xuất.",
                parent=self,
            )
            return

        if not messagebox.askyesno(
            "Phê duyệt",
            f"Phê duyệt hồ sơ {hs.ma_ho_so} (SV {hs.ma_sv})?",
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
            self.hien_thi()

    def tu_choi(self):
        hs = self._hs_dang_chon()

        if hs is None:
            messagebox.showwarning(
                "Chưa chọn hồ sơ",
                "Hãy chọn một hồ sơ cần từ chối.",
                parent=self,
            )
            return

        ly_do = simpledialog.askstring(
            "Từ chối hồ sơ",
            f"Lý do từ chối hồ sơ {hs.ma_ho_so}:",
            parent=self,
        )

        if ly_do is None:
            return

        ok, _ = thuc_hien(
            self,
            self.xet.tu_choi,
            self.tai_khoan,
            hs.ma_ho_so,
            ly_do,
        )

        if ok:
            self.hien_thi()

    def xuat_ket_qua(self):
        """Xuất danh sách đã được hội đồng phê duyệt."""
        ma_hb = self._nhan_hb.get(
            self.var_hb.get()
        )

        duong_dan = filedialog.asksaveasfilename(
            parent=self,
            title="Xuất danh sách trúng tuyển",
            defaultextension=".csv",
            initialfile="danh_sach_trung_tuyen.csv",
            filetypes=[
                ("CSV (mở bằng Excel)", "*.csv")
            ],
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
                "Đã xuất kết quả",
                f"Đã xuất {so_dong} hồ sơ đã được phê duyệt.",
                parent=self,
            )


class HopThoaiNopHoSo(tk.Toplevel):
    def __init__(self, master, xet, ql_hb, tai_khoan, khi_xong):
        super().__init__(master)

        self.xet = xet
        self.tai_khoan = tai_khoan
        self.khi_xong = khi_xong

        mo = [
            hb for hb in ql_hb.danh_sach
            if hb.dang_mo()
        ]

        if not mo:
            messagebox.showinfo(
                "Chưa có học bổng đang mở",
                "Hiện không có học bổng nào đang nhận hồ sơ.",
                parent=master,
            )
            self.destroy()
            return

        cai_dat_style(self)

        self.title("Nộp hồ sơ học bổng")
        self.configure(bg=MAU_NEN)
        self.resizable(False, False)
        self.transient(master)

        self._ma_theo_nhan = {
            f"{hb.ma_hoc_bong} - {hb.ten_hoc_bong}": hb.ma_hoc_bong
            for hb in mo
        }

        khung = tk.Frame(
            self,
            bg=MAU_NEN,
        )

        khung.pack(
            fill="both",
            expand=True,
            padx=24,
            pady=20,
        )

        khung.columnconfigure(0, weight=1)

        self.var_hb = tk.StringVar(
            value=next(iter(self._ma_theo_nhan))
        )

        self.var_sv = tk.StringVar(
            value=(
                tai_khoan.ma_sv
                if tai_khoan.vai_tro == SINH_VIEN
                else ""
            )
        )

        self.var_mon = tk.StringVar()
        self.var_ly_do = tk.StringVar()
        self.var_minh_chung = tk.StringVar()
        self.tep_chon = []

        def dong(r, nhan, widget):
            tk.Label(
                khung,
                text=nhan,
                bg=MAU_NEN,
                font=FONT_NHAN_NHO,
                fg=MAU_CHU_PHU,
                anchor="w",
            ).grid(
                row=r * 2,
                column=0,
                sticky="ew",
            )

            widget.grid(
                row=r * 2 + 1,
                column=0,
                sticky="ew",
                pady=(2, 10),
            )

        dong(
            0,
            "HỌC BỔNG ĐANG MỞ",
            ttk.Combobox(
                khung,
                textvariable=self.var_hb,
                state="readonly",
                values=list(self._ma_theo_nhan),
                width=46,
            ),
        )

        o_sv = ttk.Entry(
            khung,
            textvariable=self.var_sv,
            state=(
                "readonly"
                if tai_khoan.vai_tro == SINH_VIEN
                else "normal"
            ),
        )

        dong(
            1,
            "MÃ SINH VIÊN",
            o_sv,
        )

        self.o_mon = ttk.Entry(
            khung,
            textvariable=self.var_mon,
        )

        dong(
            2,
            "ĐIỂM MÔN THẤP NHẤT (0–10)",
            self.o_mon,
        )

        dong(
            3,
            "LÝ DO / GHI CHÚ (không bắt buộc)",
            ttk.Entry(
                khung,
                textvariable=self.var_ly_do,
            ),
        )

        dong(
            4,
            "MINH CHỨNG (TÊN TÀI LIỆU / MÃ THAM CHIẾU)",
            ttk.Entry(
                khung,
                textvariable=self.var_minh_chung,
            ),
        )

        khung_tep = tk.Frame(khung, bg=MAU_NEN)
        khung_tep.columnconfigure(0, weight=1)

        self.ds_tep = tk.Listbox(
            khung_tep,
            height=3,
            font=FONT,
            activestyle="none",
            exportselection=False,
            relief="flat",
            bd=1,
        )

        self.ds_tep.grid(
            row=0,
            column=0,
            rowspan=2,
            sticky="ew",
        )

        ttk.Button(
            khung_tep,
            text="Chọn tệp…",
            command=self._chon_tep,
        ).grid(
            row=0,
            column=1,
            padx=(KHOANG, 0),
            sticky="ew",
        )

        ttk.Button(
            khung_tep,
            text="Bỏ tệp chọn",
            command=self._bo_tep,
        ).grid(
            row=1,
            column=1,
            padx=(KHOANG, 0),
            sticky="ew",
        )

        dong(
            5,
            f"TỆP / HÌNH ẢNH MINH CHỨNG (PDF, JPG, PNG - tối đa {TOI_DA_TEP} tệp, 5 MB/tệp)",
            khung_tep,
        )

        tk.Label(
            khung,
            text=(
                "Nhập tên/mã minh chứng và/hoặc đính kèm tệp nếu học bổng yêu cầu. "
                "GPA và ĐRL lấy từ hồ sơ; hội đồng vẫn xác minh tài liệu."
            ),
            bg=MAU_NEN,
            fg=MAU_CHU_PHU,
            font=FONT_NHO,
            anchor="w",
            wraplength=420,
        ).grid(
            row=12,
            column=0,
            sticky="ew",
        )

        nut = tk.Frame(
            khung,
            bg=MAU_NEN,
        )

        nut.grid(
            row=13,
            column=0,
            sticky="e",
            pady=(14, 0),
        )

        ttk.Button(
            nut,
            text="Hủy",
            command=self.destroy,
        ).grid(
            row=0,
            column=0,
            padx=(0, KHOANG),
        )

        ttk.Button(
            nut,
            text="Nộp hồ sơ",
            style="Chinh.TButton",
            command=self._nop,
        ).grid(
            row=0,
            column=1,
        )

        self.bind(
            "<Return>",
            lambda _e: self._nop(),
        )

        self.bind(
            "<Escape>",
            lambda _e: self.destroy(),
        )

        self.grab_set()
        self.o_mon.focus_set()

    def _chon_tep(self):
        cac_duoi = " ".join(
            f"*{d}" for d in sorted(DUOI_HOP_LE)
        )

        duong_dan = filedialog.askopenfilenames(
            parent=self,
            title="Chọn tệp / hình ảnh minh chứng",
            filetypes=[
                ("PDF và hình ảnh", cac_duoi),
                ("Tất cả tệp", "*.*"),
            ],
        )

        for d in duong_dan:
            if d in self.tep_chon:
                continue

            if len(self.tep_chon) >= TOI_DA_TEP:
                messagebox.showwarning(
                    "Quá số tệp",
                    f"Chỉ được đính kèm tối đa {TOI_DA_TEP} tệp.",
                    parent=self,
                )
                break

            self.tep_chon.append(d)
            self.ds_tep.insert("end", os.path.basename(d))

    def _bo_tep(self):
        for i in reversed(self.ds_tep.curselection()):
            self.ds_tep.delete(i)
            del self.tep_chon[i]

    def _nop(self):
        ma_hb = self._ma_theo_nhan[
            self.var_hb.get()
        ]

        ok, hs = thuc_hien(
            self,
            lambda: self.xet.nop_ho_so(
                self.tai_khoan,
                self.var_sv.get(),
                ma_hb,
                so_thuc(
                    self.var_mon.get(),
                    "Điểm môn thấp nhất",
                ),
                ly_do=self.var_ly_do.get().strip(),
                minh_chung=self.var_minh_chung.get().strip(),
                tep_minh_chung=list(self.tep_chon),
            ),
        )

        if ok:
            messagebox.showinfo(
                "Thành công",
                f"Đã nộp hồ sơ {hs.ma_ho_so}.",
                parent=self,
            )

            self.destroy()
            self.khi_xong()
