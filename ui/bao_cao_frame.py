"""Trang Thống kê & báo cáo xét duyệt học bổng.

Bố cục đi theo đúng quy trình xét duyệt:
  - Thanh 5 bước (Canvas): mỗi bước hiện số liệu và số học bổng đang dừng ở bước đó;
  - 4 thẻ chỉ số chính;
  - Các tab: Theo học bổng (kèm "việc cần làm tiếp"), Trúng tuyển, Chờ hội đồng,
    Lý do không đạt & phân bố, Biểu đồ;
  - Nút xuất báo cáo Excel / PDF (kiểm tra quyền "xuat_ket_qua").

Chỉ dùng grid() trong mọi vùng chứa (không trộn pack và grid).
"""

import os
import subprocess
import sys
import tkinter as tk
from datetime import datetime
from tkinter import filedialog, messagebox, ttk

from models.ho_so_hoc_bong import HoSoHocBong as HS
from services.bao_cao_hoc_bong import TAT_CA, BaoCaoHocBong
from services.luu_tru_json import LoiFileError
from services.phan_quyen import LoiPhanQuyen, co_quyen
from services.xuat_bao_cao import MAU_TRANG_THAI, LoiXuatBaoCao, xuat_excel, xuat_pdf
from ui.style_chung import cai_dat_style
from ui.theme import (FONT, FONT_DAM, FONT_DAM_NHO, FONT_NHAN_NHO, FONT_NHO, FONT_SO_LON,
                      FONT_TIEU_DE, FONT_TIEU_DE_THE, KHOANG, MAU_CANH_BAO, MAU_CHINH, MAU_CHU,
                      MAU_CHU_PHU, MAU_DONG_LE, MAU_NEN, MAU_THANH_CONG, MAU_THE, MAU_VIEN,
                      kich_thuoc_canvas, tao_the)

MAU_CAN_XU_LY = "#FEF3C7"     # dòng cần người xử lý tiếp
MAU_HOAN_TAT = "#ECFDF5"      # dòng đã có kết quả


def _n(x):
    return f"{x:,.0f}"


def _d(x, nd=2):
    return "—" if x is None else f"{x:.{nd}f}"


class BaoCaoFrame(tk.Frame):
    """Báo cáo nằm trong vùng nội dung của cửa sổ chính."""

    def __init__(self, master, ql_sv, ql_hb, xet, tai_khoan=None):
        super().__init__(master, bg=MAU_NEN)
        cai_dat_style(self)
        self.ql_sv = ql_sv
        self.ql_hb = ql_hb
        self.xet = xet
        self.tai_khoan = tai_khoan
        self._bc = None
        self._ma_theo_nhan = {}
        self.columnconfigure(0, weight=1)
        self.rowconfigure(4, weight=1)

        self._dung_tieu_de()
        self._dung_thanh_cong_cu()
        self._dung_quy_trinh()
        self._dung_the_chi_so()
        self._dung_cac_tab()
        self.var_trang_thai = tk.StringVar()
        tk.Label(self, textvariable=self.var_trang_thai, bg=MAU_NEN, fg=MAU_CHU_PHU,
                 font=FONT_NHO, anchor="w").grid(row=5, column=0, sticky="ew", pady=(KHOANG, 0))
        self.lam_moi()

    # ------------------------------------------------------------------ dựng giao diện
    def _dung_tieu_de(self):
        khung = tk.Frame(self, bg=MAU_NEN)
        khung.grid(row=0, column=0, sticky="ew", pady=(0, KHOANG))
        khung.columnconfigure(0, weight=1)
        tk.Label(khung, text="Thống kê & báo cáo xét duyệt", bg=MAU_NEN, fg=MAU_CHU,
                 font=FONT_TIEU_DE, anchor="w").grid(row=0, column=0, sticky="ew")
        tk.Label(khung, text="Mỗi hồ sơ đi qua 5 bước. Thanh bên dưới cho biết đã có bao nhiêu hồ sơ ở "
                             "từng bước và học bổng nào đang chờ ai xử lý.",
                 bg=MAU_NEN, fg=MAU_CHU_PHU, font=FONT_NHO, anchor="w", justify="left",
                 wraplength=900).grid(row=1, column=0, sticky="ew")

    def _dung_thanh_cong_cu(self):
        khung = tk.Frame(self, bg=MAU_NEN)
        khung.grid(row=1, column=0, sticky="ew", pady=(0, KHOANG))
        khung.columnconfigure(2, weight=1)
        tk.Label(khung, text="Phạm vi:", bg=MAU_NEN, fg=MAU_CHU, font=FONT).grid(row=0, column=0, padx=(0, 6))
        self.var_pham_vi = tk.StringVar(value=TAT_CA)
        self.cb_pham_vi = ttk.Combobox(khung, textvariable=self.var_pham_vi, state="readonly", width=42)
        self.cb_pham_vi.grid(row=0, column=1, sticky="w")
        self.cb_pham_vi.bind("<<ComboboxSelected>>", lambda _e: self._dung_bao_cao())
        ttk.Button(khung, text="Làm mới", command=self.lam_moi).grid(row=0, column=3, padx=(0, 6))
        self.nut_excel = ttk.Button(khung, text="Xuất Excel (.xlsx)", style="Chinh.TButton",
                                    command=self.xuat_excel)
        self.nut_excel.grid(row=0, column=4, padx=(0, 6))
        self.nut_pdf = ttk.Button(khung, text="Xuất PDF", style="Chinh.TButton", command=self.xuat_pdf)
        self.nut_pdf.grid(row=0, column=5)
        if self.tai_khoan is not None and not co_quyen(self.tai_khoan, "xuat_ket_qua"):
            for nut in (self.nut_excel, self.nut_pdf):
                nut.state(["disabled"])

    def _dung_quy_trinh(self):
        the = tao_the(self)
        the.grid(row=2, column=0, sticky="ew", pady=(0, KHOANG))
        the.columnconfigure(0, weight=1)
        tk.Label(the, text="QUY TRÌNH XÉT DUYỆT", bg=MAU_THE, fg=MAU_CHU_PHU, font=FONT_NHAN_NHO,
                 anchor="w").grid(row=0, column=0, sticky="ew", padx=14, pady=(10, 0))
        self.cv_buoc = tk.Canvas(the, bg=MAU_THE, height=150, highlightthickness=0)
        self.cv_buoc.grid(row=1, column=0, sticky="ew", padx=10, pady=(2, 4))
        self.cv_buoc.bind("<Configure>", lambda _e: self._ve_quy_trinh())
        tk.Label(the, text="Viền cam = có học bổng đang chờ người xử lý ở bước đó. Bước 2 và 3 do cán bộ "
                           "CTSV làm cùng lúc bằng nút 'Lọc & xếp hạng' ở trang Hồ sơ học bổng.",
                 bg=MAU_THE, fg=MAU_CHU_PHU, font=FONT_NHO, anchor="w", justify="left",
                 wraplength=900).grid(row=2, column=0, sticky="ew", padx=14, pady=(0, 10))

    def _dung_the_chi_so(self):
        khung = tk.Frame(self, bg=MAU_NEN)
        khung.grid(row=3, column=0, sticky="ew", pady=(0, KHOANG))
        self._the_so = []
        for i, tieu_de in enumerate(("HỒ SƠ", "SUẤT ĐÃ CẤP", "KINH PHÍ ĐÃ DUYỆT (VNĐ)", "ĐIỂM XÉT TRUNG BÌNH")):
            khung.columnconfigure(i, weight=1, uniform="the_so")
            the = tao_the(khung)
            the.grid(row=0, column=i, sticky="nsew", padx=(0 if i == 0 else KHOANG, 0))
            the.columnconfigure(0, weight=1)
            tk.Label(the, text=tieu_de, bg=MAU_THE, fg=MAU_CHU_PHU, font=FONT_NHAN_NHO,
                     anchor="w").grid(row=0, column=0, sticky="ew", padx=12, pady=(8, 0))
            so, phu = tk.StringVar(), tk.StringVar()
            tk.Label(the, textvariable=so, bg=MAU_THE, fg=MAU_CHU, font=FONT_SO_LON,
                     anchor="w").grid(row=1, column=0, sticky="ew", padx=12)
            tk.Label(the, textvariable=phu, bg=MAU_THE, fg=MAU_CHU_PHU, font=FONT_NHO,
                     anchor="w").grid(row=2, column=0, sticky="ew", padx=12, pady=(0, 8))
            self._the_so.append((so, phu))

    def _dung_cac_tab(self):
        self.tabs = ttk.Notebook(self)
        self.tabs.grid(row=4, column=0, sticky="nsew")

        self.tr_hb = self._tab_bang(
            "Theo học bổng",
            "Mỗi dòng là một học bổng. Dòng vàng: đang chờ người xử lý; dòng xanh: đã có kết quả.",
            [("ma", "Mã", 50, "center"), ("ten", "Tên học bổng", 190, "w"), ("tt", "Trạng thái", 80, "center"),
             ("buoc", "Đang ở bước", 215, "w"), ("viec", "Việc cần làm tiếp", 330, "w"),
             ("suat", "Suất", 45, "e"), ("hs", "Hồ sơ", 48, "e"), ("cho", "Chờ xét", 58, "e"),
             ("kd", "Không đạt", 70, "e"), ("dx", "Đề xuất", 62, "e"), ("db", "Dự bị", 52, "e"),
             ("dd", "Đã duyệt", 66, "e"), ("tc", "Từ chối", 60, "e"), ("cl", "Còn lại", 58, "e"),
             ("ld", "Lấp đầy", 58, "e"), ("kp", "Kinh phí đã duyệt", 115, "e"), ("dtb", "Điểm TB", 62, "e")])
        self.tr_hb.tag_configure("can_xu_ly", background=MAU_CAN_XU_LY)
        self.tr_hb.tag_configure("hoan_tat", background=MAU_HOAN_TAT)

        self.tr_tt = self._tab_bang(
            "Trúng tuyển",
            "Sinh viên đã được Hội đồng phê duyệt.",
            [("stt", "STT", 45, "center"), ("sv", "Mã SV", 100, "center"), ("ten", "Họ và tên", 170, "w"),
             ("lop", "Lớp", 80, "center"), ("hb", "Học bổng", 190, "w"), ("gpa", "GPA", 55, "e"),
             ("drl", "ĐRL", 55, "e"), ("diem", "Điểm xét", 70, "e"), ("hang", "Hạng", 50, "center"),
             ("tien", "Số tiền (VNĐ)", 110, "e"), ("duyet", "Người duyệt", 110, "w")])

        self.tr_cd = self._tab_bang(
            "Chờ hội đồng",
            "Hồ sơ Đề xuất (Hội đồng cần duyệt) và Dự bị (thay thế khi có hồ sơ bị từ chối).",
            [("stt", "STT", 45, "center"), ("sv", "Mã SV", 100, "center"), ("ten", "Họ và tên", 170, "w"),
             ("hb", "Học bổng", 190, "w"), ("tt", "Trạng thái", 80, "center"), ("hang", "Hạng", 50, "center"),
             ("diem", "Điểm xét", 70, "e"), ("dx", "Người đề xuất", 110, "w")])
        self.tr_cd.tag_configure("de_xuat", background=MAU_CAN_XU_LY)

        # Tab phân bố: 3 bảng nhỏ cạnh nhau
        tab = tk.Frame(self.tabs, bg=MAU_THE)
        self.tabs.add(tab, text="Lý do không đạt & phân bố")
        tab.rowconfigure(0, weight=1)
        for i, (w, tl) in enumerate(((2, "Lý do hồ sơ không đạt"), (1, "Theo lớp"), (1, "Theo học lực"))):
            tab.columnconfigure(i, weight=w)
        self.tr_ld = self._bang_nho(tab, 0, "Lý do hồ sơ không đạt",
                                    [("ly", "Lý do", 260, "w"), ("n", "Số hồ sơ", 70, "e")])
        self.tr_lop = self._bang_nho(tab, 1, "Hồ sơ / trúng tuyển theo lớp",
                                     [("lop", "Lớp", 80, "center"), ("hs", "Hồ sơ", 55, "e"),
                                      ("tt", "Trúng", 55, "e")])
        self.tr_hl = self._bang_nho(tab, 2, "Hồ sơ / trúng tuyển theo học lực",
                                    [("hl", "Học lực", 90, "w"), ("hs", "Hồ sơ", 55, "e"),
                                     ("tt", "Trúng", 55, "e")])

        # Tab biểu đồ
        tab = tk.Frame(self.tabs, bg=MAU_THE)
        self.tabs.add(tab, text="Biểu đồ")
        tab.columnconfigure(0, weight=1)
        tab.rowconfigure(0, weight=1)
        self.cv_bd = tk.Canvas(tab, bg=MAU_THE, highlightthickness=0)
        self.cv_bd.grid(row=0, column=0, sticky="nsew", padx=10, pady=10)
        self.cv_bd.bind("<Configure>", lambda _e: self._ve_bieu_do())

    def _tab_bang(self, ten_tab, ghi_chu, cot):
        tab = tk.Frame(self.tabs, bg=MAU_THE)
        self.tabs.add(tab, text=ten_tab)
        tab.columnconfigure(0, weight=1)
        tab.rowconfigure(1, weight=1)
        tk.Label(tab, text=ghi_chu, bg=MAU_THE, fg=MAU_CHU_PHU, font=FONT_NHO, anchor="w").grid(
            row=0, column=0, columnspan=2, sticky="ew", padx=10, pady=(8, 4))
        return self._tao_bang(tab, 1, 0, cot)

    def _bang_nho(self, tab, cot_luoi, tieu_de, cot):
        khung = tk.Frame(tab, bg=MAU_THE)
        khung.grid(row=0, column=cot_luoi, sticky="nsew", padx=6, pady=6)
        khung.columnconfigure(0, weight=1)
        khung.rowconfigure(1, weight=1)
        tk.Label(khung, text=tieu_de, bg=MAU_THE, fg=MAU_CHU, font=FONT_DAM, anchor="w").grid(
            row=0, column=0, columnspan=2, sticky="ew", pady=(0, 4))
        return self._tao_bang(khung, 1, 0, cot)

    @staticmethod
    def _tao_bang(cha, hang, cot_dau, cot):
        """Treeview + thanh cuộn dọc/ngang, chỉ dùng grid."""
        khung = tk.Frame(cha, bg=MAU_THE)
        khung.grid(row=hang, column=cot_dau, sticky="nsew", padx=6, pady=(0, 6))
        khung.columnconfigure(0, weight=1)
        khung.rowconfigure(0, weight=1)
        tr = ttk.Treeview(khung, columns=[c[0] for c in cot], show="headings", selectmode="browse")
        for khoa, nhan, rong, canh in cot:
            tr.heading(khoa, text=nhan)
            tr.column(khoa, width=rong, minwidth=40, anchor=canh, stretch=canh == "w")
        doc = ttk.Scrollbar(khung, orient="vertical", command=tr.yview)
        ngang = ttk.Scrollbar(khung, orient="horizontal", command=tr.xview)
        tr.configure(yscrollcommand=doc.set, xscrollcommand=ngang.set)
        tr.grid(row=0, column=0, sticky="nsew")
        doc.grid(row=0, column=1, sticky="ns")
        ngang.grid(row=1, column=0, sticky="ew")
        tr.tag_configure("le", background=MAU_DONG_LE)
        return tr

    # ------------------------------------------------------------------ dữ liệu
    def lam_moi(self):
        """Nạp lại dữ liệu từ file rồi tính lại toàn bộ thống kê."""
        try:
            self.ql_sv.tai_du_lieu()
            self.ql_hb.doc_du_lieu()
            self.xet.doc_du_lieu()
        except (LoiFileError, ValueError, OSError) as e:
            messagebox.showerror("Không đọc được dữ liệu", str(e), parent=self)
            return
        cu = self.var_pham_vi.get()
        self._ma_theo_nhan = {TAT_CA: None}
        for hb in self.ql_hb.danh_sach:
            self._ma_theo_nhan[f"{hb.ma_hoc_bong} - {hb.ten_hoc_bong}"] = hb.ma_hoc_bong
        self.cb_pham_vi.configure(values=list(self._ma_theo_nhan))
        if cu not in self._ma_theo_nhan:
            self.var_pham_vi.set(TAT_CA)
        self._dung_bao_cao()

    def _dung_bao_cao(self):
        ma = self._ma_theo_nhan.get(self.var_pham_vi.get())
        try:
            self._bc = BaoCaoHocBong.tao(self.ql_sv, self.ql_hb, self.xet.danh_sach_ho_so, ma_hb=ma)
        except (ValueError, OSError) as e:
            messagebox.showerror("Không tạo được báo cáo", str(e), parent=self)
            return
        self._do_the_chi_so()
        self._do_bang()
        self._ve_quy_trinh()
        self._ve_bieu_do()
        self.var_trang_thai.set(
            f"Cập nhật lúc {datetime.now():%H:%M:%S} · Phạm vi: {self._bc.pham_vi}"
            + ("" if self._bc.co_du_lieu() else " · Chưa có hồ sơ nào trong phạm vi này"))

    def _do_the_chi_so(self):
        t = self._bc.tong_quan
        gia_tri = (
            (str(t["tong_ho_so"]), f"{t['so_sinh_vien_nop']} sinh viên đã nộp"),
            (f"{t[HS.DA_DUYET]} / {t['tong_suat']}", f"Còn {t['suat_con_lai']} suất · lấp đầy "
                                                     f"{t['ty_le_lap_day'] * 100:.1f}%"),
            (_n(t["kinh_phi_da_duyet"]), f"Tối đa {_n(t['kinh_phi_toi_da'])} VNĐ"),
            (_d(t["diem_tb"]), "Thang 100 (hồ sơ đã được chấm)"),
        )
        for (so, phu), (a, b) in zip(self._the_so, gia_tri):
            so.set(a)
            phu.set(b)

    @staticmethod
    def _xoa(tr):
        tr.delete(*tr.get_children())

    def _do_bang(self):
        bc = self._bc
        self._xoa(self.tr_hb)
        for h in bc.theo_hoc_bong:
            tag = ()
            if h["buoc_so"] and h["buoc_so"][0] in (2, 4):
                tag = ("can_xu_ly",)
            elif h["buoc_so"] == (5,):
                tag = ("hoan_tat",)
            self.tr_hb.insert("", "end", tags=tag, values=(
                h["ma_hb"], h["ten_hb"], h["trang_thai_xet"], h["buoc_hien_tai"], h["viec_can_lam"],
                h["so_suat"], h["tong_ho_so"], *[h[tt] for tt in HS.CAC_TRANG_THAI], h["suat_con_lai"],
                f"{h['ty_le_lap_day'] * 100:.0f}%", _n(h["kinh_phi_da_duyet"]), _d(h["diem_tb"])))

        self._xoa(self.tr_tt)
        for i, d in enumerate(bc.trung_tuyen, start=1):
            self.tr_tt.insert("", "end", tags=("le",) if i % 2 == 0 else (), values=(
                i, d["ma_sv"], d["ho_ten"], d["lop"], d["ten_hb"], _d(d["gpa"]), _d(d["drl"], 0),
                _d(d["diem_xet"]), d["hang"] or "", _n(d["gia_tri"]), d["nguoi_duyet"]))

        self._xoa(self.tr_cd)
        for i, d in enumerate(bc.cho_duyet, start=1):
            self.tr_cd.insert("", "end", tags=("de_xuat",) if d["trang_thai"] == HS.DE_XUAT else (), values=(
                i, d["ma_sv"], d["ho_ten"], d["ten_hb"], d["trang_thai"], d["hang"] or "",
                _d(d["diem_xet"]), d["nguoi_de_xuat"]))

        self._xoa(self.tr_ld)
        for ly, n in bc.ly_do_khong_dat:
            self.tr_ld.insert("", "end", values=(ly, n))
        self._xoa(self.tr_lop)
        for lop, a, b in bc.theo_lop:
            self.tr_lop.insert("", "end", values=(lop, a, b))
        self._xoa(self.tr_hl)
        for hl, a, b in bc.theo_hoc_luc:
            self.tr_hl.insert("", "end", values=(hl, a, b))

    # ------------------------------------------------------------------ vẽ Canvas
    def _ve_quy_trinh(self):
        cv = self.cv_buoc
        cv.delete("all")
        if self._bc is None:
            return
        rong, cao = kich_thuoc_canvas(cv)
        n, khoang, le = len(self._bc.cac_buoc), 26, 4
        bw = (rong - 2 * le - (n - 1) * khoang) / n
        so_hb_o_buoc = {}
        for h in self._bc.theo_hoc_bong:
            for b in h["buoc_so"]:
                so_hb_o_buoc[str(b)] = so_hb_o_buoc.get(str(b), 0) + 1
        for i, (so, ten, nguoi, so_lieu, ghi) in enumerate(self._bc.cac_buoc):
            x0, y0, x1, y1 = le + i * (bw + khoang), 4, le + i * (bw + khoang) + bw, cao - 4
            k = so_hb_o_buoc.get(so, 0)
            can_xu_ly = k > 0 and so in ("2", "3", "4")
            mau_vien = MAU_CANH_BAO if can_xu_ly else (MAU_CHINH if k else MAU_VIEN)
            cv.create_rectangle(x0, y0, x1, y1, fill=MAU_THE, outline=mau_vien, width=2 if k else 1)
            cv.create_oval(x0 + 10, y0 + 10, x0 + 32, y0 + 32, fill=MAU_CHINH, outline="")
            cv.create_text(x0 + 21, y0 + 21, text=so, fill="white", font=FONT_DAM_NHO)
            cv.create_text(x0 + 40, y0 + 21, text=ten, anchor="w", font=FONT_DAM, fill=MAU_CHU)
            cv.create_text(x0 + 10, y0 + 46, text=nguoi, anchor="w", font=FONT_NHO, fill=MAU_CHU_PHU)
            for j, (nhan, gia_tri) in enumerate(so_lieu.items()):
                y = y0 + 68 + j * 20
                cv.create_text(x0 + 10, y, text=nhan, anchor="w", font=FONT_NHO, fill=MAU_CHU_PHU)
                cv.create_text(x1 - 10, y, text=str(gia_tri), anchor="e", font=FONT_DAM, fill=MAU_CHU)
            cv.create_text(x0 + 10, y1 - 14, anchor="w", font=FONT_NHAN_NHO,
                           fill=MAU_CANH_BAO if can_xu_ly else (MAU_CHINH if k else MAU_CHU_PHU),
                           text=f"{k} học bổng đang ở bước này" if k else "Chưa có học bổng ở bước này")
            if i < n - 1:
                cx, cy = x1 + khoang / 2, (y0 + y1) / 2
                cv.create_polygon(cx - 7, cy - 9, cx + 7, cy, cx - 7, cy + 9, fill=MAU_CHU_PHU, outline="")

    def _ve_bieu_do(self):
        cv = self.cv_bd
        cv.delete("all")
        if self._bc is None:
            return
        rong, cao = kich_thuoc_canvas(cv)
        ds = self._bc.theo_hoc_bong
        cv.create_text(4, 6, anchor="nw", font=FONT_TIEU_DE_THE, fill=MAU_CHU,
                       text="Số hồ sơ theo trạng thái của từng học bổng")
        # Chú thích
        x = 4
        for tt in HS.CAC_TRANG_THAI:
            cv.create_rectangle(x, 38, x + 12, 50, fill="#" + MAU_TRANG_THAI[tt], outline="")
            ban = cv.create_text(x + 18, 44, anchor="w", text=tt, font=FONT_NHO, fill=MAU_CHU)
            x = cv.bbox(ban)[2] + 18
        if not ds or not self._bc.co_du_lieu():
            cv.create_text(rong / 2, cao / 2, text="Chưa có hồ sơ để vẽ biểu đồ", font=FONT, fill=MAU_CHU_PHU)
            return
        nhan_rong, top, day = min(300, max(170, int(rong * 0.3))), 66, 12
        vung = max(rong - nhan_rong - 100, 50)
        so_ky_tu = max(10, (nhan_rong - 20) // 7)
        lon_nhat = max(h["tong_ho_so"] for h in ds) or 1
        hang = min(40, (cao - top - day) / max(len(ds), 1))
        for i, h in enumerate(ds):
            y = top + i * hang
            ten = h["ten_hb"] if len(h["ten_hb"]) <= so_ky_tu - 7 else h["ten_hb"][:so_ky_tu - 8] + "…"
            cv.create_text(nhan_rong - 8, y + hang * 0.4, anchor="e", font=FONT_NHO, fill=MAU_CHU,
                           text=f"{h['ma_hb']} · {ten}")
            x = nhan_rong
            for tt in HS.CAC_TRANG_THAI:
                v = h[tt]
                if not v:
                    continue
                w = vung * v / lon_nhat
                cv.create_rectangle(x, y, x + w, y + hang * 0.7, fill="#" + MAU_TRANG_THAI[tt], outline="white")
                if w >= 16:
                    cv.create_text(x + w / 2, y + hang * 0.35, text=str(v), fill="white", font=FONT_DAM_NHO)
                x += w
            cv.create_text(x + 8, y + hang * 0.35, anchor="w", text=f"{h['tong_ho_so']} hồ sơ",
                           font=FONT_NHO, fill=MAU_CHU_PHU)
        cv.create_line(nhan_rong, top - 4, nhan_rong, top + len(ds) * hang, fill=MAU_VIEN)

    # ------------------------------------------------------------------ xuất báo cáo
    def xuat_excel(self):
        self._xuat("Excel", ".xlsx", [("Tệp Excel", "*.xlsx")], xuat_excel)

    def xuat_pdf(self):
        self._xuat("PDF", ".pdf", [("Tệp PDF", "*.pdf")], xuat_pdf)

    def _xuat(self, ten, duoi, kieu_file, ham_xuat):
        if self._bc is None:
            return
        if not self._bc.co_du_lieu():
            messagebox.showinfo("Chưa có dữ liệu",
                                "Phạm vi đang chọn chưa có hồ sơ nào nên chưa có gì để xuất.", parent=self)
            return
        duong_dan = filedialog.asksaveasfilename(
            parent=self, title=f"Lưu báo cáo {ten}", defaultextension=duoi, filetypes=kieu_file,
            initialfile=f"BaoCao_ThongKe_HocBong_{datetime.now():%Y%m%d_%H%M}{duoi}")
        if not duong_dan:
            return
        try:
            self._dung_bao_cao()    # số liệu mới nhất tại thời điểm xuất
            ket_qua = ham_xuat(self._bc, duong_dan, self.tai_khoan, getattr(self.xet, "nhat_ky", None))
        except LoiPhanQuyen as e:
            messagebox.showerror("Không có quyền", str(e), parent=self)
            return
        except (LoiXuatBaoCao, ValueError, OSError) as e:
            messagebox.showerror(f"Không xuất được {ten}", str(e), parent=self)
            return
        if messagebox.askyesno("Xuất báo cáo thành công",
                               f"Đã lưu:\n{ket_qua}\n\nMở file ngay?", parent=self):
            self._mo_file(ket_qua)

    def _mo_file(self, duong_dan):
        try:
            if sys.platform.startswith("win"):
                os.startfile(duong_dan)                       # noqa: S606 - mở bằng ứng dụng mặc định
            elif sys.platform == "darwin":
                subprocess.Popen(["open", duong_dan])
            else:
                subprocess.Popen(["xdg-open", duong_dan])
        except OSError as e:
            messagebox.showwarning("Không mở được file", f"Hãy mở thủ công:\n{duong_dan}\n\n{e}", parent=self)
