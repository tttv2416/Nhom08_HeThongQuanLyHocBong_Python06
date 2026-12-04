"""Trang báo cáo tổng hợp sinh viên, học bổng và hồ sơ."""

import tkinter as tk
from tkinter import ttk

from models.ho_so_hoc_bong import HoSoHocBong as HS
from services.thong_ke_ho_so import ThongKe
from services.thong_ke_sinh_vien import tong_quan
from ui.theme import (
    FONT,
    FONT_DAM_NHO,
    FONT_NHO,
    FONT_TIEU_DE,
    FONT_TIEU_DE_THE,
    KHOANG,
    MAU_CHINH,
    MAU_CHU,
    MAU_CHU_PHU,
    MAU_NEN,
    MAU_THE,
    tao_the,
)
from ui.tien_ich import thuc_hien


class BaoCaoFrame(tk.Frame):
    """Báo cáo nằm trong vùng nội dung của cửa sổ chính."""

    def __init__(self, master, ql_sv, ql_hb, xet):
        super().__init__(master, bg=MAU_NEN)
        self.ql_sv = ql_sv
        self.ql_hb = ql_hb
        self.xet = xet
        self.columnconfigure(0, weight=1)
        self.rowconfigure(1, weight=1)

        tk.Label(
            self,
            text="Báo cáo tổng hợp",
            bg=MAU_NEN,
            fg=MAU_CHU,
            font=FONT_TIEU_DE,
            anchor="w",
        ).grid(row=0, column=0, sticky="ew", pady=(0, KHOANG))

        the = tao_the(self)
        the.grid(row=1, column=0, sticky="nsew")
        the.columnconfigure(0, weight=1)
        the.rowconfigure(0, weight=1)
        noi = tk.Frame(the, bg=MAU_THE)
        noi.grid(row=0, column=0, sticky="nsew", padx=24, pady=20)
        noi.columnconfigure(0, weight=1)
        self.var_sinh_vien = tk.StringVar()
        self.var_hoc_bong = tk.StringVar()
        self.var_ho_so = tk.StringVar()
        for hang, (tieu_de, bien) in enumerate(
            (
                ("SINH VIÊN", self.var_sinh_vien),
                ("HỌC BỔNG", self.var_hoc_bong),
                ("HỒ SƠ XÉT DUYỆT", self.var_ho_so),
            )
        ):
            tk.Label(
                noi,
                text=tieu_de,
                bg=MAU_THE,
                fg=MAU_CHU_PHU,
                font=FONT_NHO,
                anchor="w",
            ).grid(row=hang * 2, column=0, sticky="ew", pady=(0, 3 if hang == 0 else KHOANG))
            tk.Label(
                noi,
                textvariable=bien,
                bg=MAU_THE,
                fg=MAU_CHU,
                font=FONT_TIEU_DE_THE if hang == 0 else FONT,
                anchor="w",
                justify="left",
                wraplength=760,
            ).grid(row=hang * 2 + 1, column=0, sticky="ew", pady=(0, KHOANG * 2))
        nut = ttk.Frame(noi, style="The.TFrame")
        nut.grid(row=6, column=0, sticky="e")
        ttk.Button(nut, text="Làm mới", command=self.lam_moi).grid(row=0, column=0)
        self.lam_moi()

    def lam_moi(self):
        ok_sv, ds_sv = thuc_hien(self, self._tai_sinh_vien)
        ok_hb, _ = thuc_hien(self, self.ql_hb.doc_du_lieu)
        if not ok_sv or not ok_hb:
            return
        s = tong_quan(ds_sv)
        self.var_sinh_vien.set(
            f"{s['tong']} sinh viên · {s['so_lop']} lớp · GPA trung bình {s['gpa_tb']:.2f}"
        )
        self.var_hoc_bong.set(f"{len(self.ql_hb.danh_sach)} học bổng · {self.ql_hb.tong_so_suat()} suất")
        kq = ThongKe.tong_hop(self.xet.danh_sach_ho_so)
        trang_thai = " · ".join(
            f"{tt}: {kq[tt]}" for tt in HS.CAC_TRANG_THAI
        )
        self.var_ho_so.set(
            f"{kq['tong_ho_so']} hồ sơ · {trang_thai or 'Chưa có hồ sơ'}\n"
            f"Kinh phí đã duyệt: {kq['tong_tien']:,.0f} VNĐ"
        )

    def _tai_sinh_vien(self):
        self.ql_sv.tai_du_lieu()
        return self.ql_sv.danh_sach()
