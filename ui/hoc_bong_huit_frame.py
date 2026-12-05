
import threading
import tkinter as tk
from tkinter import ttk, messagebox
import webbrowser
from html import escape

from tkinterweb import HtmlFrame

from services.scraper_hoc_bong import ScraperHocBongHUIT


class HocBongHUITFrame(tk.Frame):
    """
    Giao diện tra cứu học bổng HUIT.

    Bố cục:
    - Thanh tiêu đề.
    - Thanh tìm kiếm và cập nhật dữ liệu.
    - Danh sách học bổng hiển thị toàn màn hình.
    - Nhấp đúp vào học bổng để mở cửa sổ chi tiết riêng.
    """

    MAU_NEN = "#F3F6FB"
    MAU_TRANG = "#FFFFFF"
    MAU_CHU = "#1F2937"
    MAU_PHU = "#64748B"
    MAU_XANH = "#174A7E"
    MAU_XANH_NHAT = "#EAF2FB"
    MAU_VIEN = "#E2E8F0"

    def __init__(self, parent, *args, **kwargs):
        super().__init__(
            parent,
            bg=self.MAU_NEN,
            *args,
            **kwargs
        )

        self.scraper = ScraperHocBongHUIT()

        self.du_lieu = []
        self.du_lieu_hien_thi = []

        self.dang_cap_nhat = False

        self._tao_style()
        self._tao_giao_dien()
        self.tai_du_lieu()

    # ---------------------------------------------------------
    # STYLE
    # ---------------------------------------------------------

    def _tao_style(self):
        style = ttk.Style()

        try:
            style.theme_use("clam")
        except tk.TclError:
            pass

        style.configure(
            "HUIT.Treeview",
            background=self.MAU_TRANG,
            foreground=self.MAU_CHU,
            fieldbackground=self.MAU_TRANG,
            rowheight=45,
            borderwidth=0,
            font=("Segoe UI", 10),
        )

        style.configure(
            "HUIT.Treeview.Heading",
            background="#EAF0F7",
            foreground=self.MAU_XANH,
            font=("Segoe UI", 10, "bold"),
            relief="flat",
            padding=(10, 13),
        )

        style.map(
            "HUIT.Treeview",
            background=[("selected", "#DCEBFA")],
            foreground=[("selected", self.MAU_XANH)],
        )

    # ---------------------------------------------------------
    # TẠO GIAO DIỆN
    # ---------------------------------------------------------

    def _tao_giao_dien(self):
        self.pack(fill="both", expand=True)

        khung_chinh = tk.Frame(
            self,
            bg=self.MAU_NEN
        )

        khung_chinh.pack(
            fill="both",
            expand=True,
            padx=20,
            pady=16
        )

        khung_chinh.rowconfigure(2, weight=1)
        khung_chinh.columnconfigure(0, weight=1)

        # HEADER

        header = tk.Frame(
            khung_chinh,
            bg=self.MAU_XANH,
            height=105
        )

        header.grid(
            row=0,
            column=0,
            sticky="ew"
        )

        header.grid_propagate(False)

        khung_tieu_de = tk.Frame(
            header,
            bg=self.MAU_XANH
        )

        khung_tieu_de.pack(
            side="left",
            fill="both",
            expand=True,
            padx=24,
            pady=18
        )

        tk.Label(
            khung_tieu_de,
            text="TRA CỨU HỌC BỔNG HUIT",
            bg=self.MAU_XANH,
            fg="white",
            font=("Segoe UI", 19, "bold"),
        ).pack(anchor="w")

        tk.Label(
            khung_tieu_de,
            text="Thông tin học bổng và chính sách hỗ trợ sinh viên",
            bg=self.MAU_XANH,
            fg="#DCEBFA",
            font=("Segoe UI", 10),
        ).pack(
            anchor="w",
            pady=(5, 0)
        )

        # TOOLBAR

        toolbar = tk.Frame(
            khung_chinh,
            bg=self.MAU_TRANG,
            highlightbackground=self.MAU_VIEN,
            highlightthickness=1
        )

        toolbar.grid(
            row=1,
            column=0,
            sticky="ew",
            pady=(14, 10)
        )

        toolbar_inner = tk.Frame(
            toolbar,
            bg=self.MAU_TRANG
        )

        toolbar_inner.pack(
            fill="x",
            padx=16,
            pady=13
        )

        tk.Label(
            toolbar_inner,
            text="Tìm kiếm",
            bg=self.MAU_TRANG,
            fg=self.MAU_CHU,
            font=("Segoe UI", 10, "bold"),
        ).pack(
            side="left",
            padx=(0, 10)
        )

        self.entry_tim_kiem = tk.Entry(
            toolbar_inner,
            font=("Segoe UI", 10),
            bg="#F8FAFC",
            fg=self.MAU_CHU,
            relief="flat",
            highlightthickness=1,
            highlightbackground=self.MAU_VIEN,
            highlightcolor=self.MAU_XANH,
        )

        self.entry_tim_kiem.pack(
            side="left",
            fill="x",
            expand=True,
            ipady=9,
            padx=(0, 10)
        )

        self.entry_tim_kiem.bind(
            "<KeyRelease>",
            self.tim_kiem
        )

        self.btn_xoa_tim_kiem = tk.Button(
            toolbar_inner,
            text="Xóa",
            command=self.xoa_tim_kiem,
            bg="#E8EEF5",
            fg=self.MAU_XANH,
            activebackground="#D8E5F2",
            activeforeground=self.MAU_XANH,
            relief="flat",
            cursor="hand2",
            font=("Segoe UI", 9, "bold"),
            padx=14,
            pady=8,
        )

        self.btn_xoa_tim_kiem.pack(
            side="left",
            padx=(0, 8)
        )

        self.btn_cap_nhat = tk.Button(
            toolbar_inner,
            text="↻  Cập nhật website",
            command=self.cap_nhat_du_lieu,
            bg=self.MAU_XANH,
            fg="white",
            activebackground="#10385F",
            activeforeground="white",
            relief="flat",
            cursor="hand2",
            font=("Segoe UI", 9, "bold"),
            padx=15,
            pady=8,
        )

        self.btn_cap_nhat.pack(side="left")

        # STATUS

        self.lbl_trang_thai = tk.Label(
            khung_chinh,
            text="",
            bg=self.MAU_NEN,
            fg=self.MAU_PHU,
            font=("Segoe UI", 9),
            anchor="w",
        )

        self.lbl_trang_thai.grid(
            row=2,
            column=0,
            sticky="ew"
        )

        # DANH SÁCH HỌC BỔNG

        khung_danh_sach = tk.Frame(
            khung_chinh,
            bg=self.MAU_TRANG,
            highlightbackground=self.MAU_VIEN,
            highlightthickness=1
        )

        khung_danh_sach.grid(
            row=3,
            column=0,
            sticky="nsew",
            pady=(0, 5)
        )

        khung_chinh.rowconfigure(3, weight=1)

        khung_danh_sach.rowconfigure(1, weight=1)
        khung_danh_sach.columnconfigure(0, weight=1)

        header_danh_sach = tk.Frame(
            khung_danh_sach,
            bg=self.MAU_TRANG
        )

        header_danh_sach.grid(
            row=0,
            column=0,
            sticky="ew",
            padx=16,
            pady=14
        )

        tk.Label(
            header_danh_sach,
            text="DANH SÁCH HỌC BỔNG",
            bg=self.MAU_TRANG,
            fg=self.MAU_CHU,
            font=("Segoe UI", 13, "bold"),
        ).pack(anchor="w")

        self.lbl_so_luong = tk.Label(
            header_danh_sach,
            text="0 học bổng",
            bg=self.MAU_TRANG,
            fg=self.MAU_PHU,
            font=("Segoe UI", 9),
        )

        self.lbl_so_luong.pack(
            anchor="w",
            pady=(4, 0)
        )

        khung_tree = tk.Frame(
            khung_danh_sach,
            bg=self.MAU_TRANG
        )

        khung_tree.grid(
            row=1,
            column=0,
            sticky="nsew",
            padx=12,
            pady=(0, 12)
        )

        khung_tree.rowconfigure(0, weight=1)
        khung_tree.columnconfigure(0, weight=1)

        self.tree = ttk.Treeview(
            khung_tree,
            columns=("stt", "ten", "ngay"),
            show="headings",
            style="HUIT.Treeview",
            selectmode="browse",
        )

        self.tree.heading(
            "stt",
            text="STT"
        )

        self.tree.heading(
            "ten",
            text="Tên học bổng"
        )

        self.tree.heading(
            "ngay",
            text="Ngày cập nhật"
        )

        self.tree.column(
            "stt",
            width=70,
            minwidth=60,
            anchor="center",
            stretch=False
        )

        self.tree.column(
            "ten",
            width=750,
            minwidth=250,
            anchor="w"
        )

        self.tree.column(
            "ngay",
            width=180,
            minwidth=130,
            anchor="center",
            stretch=False
        )

        thanh_cuon = ttk.Scrollbar(
            khung_tree,
            orient="vertical",
            command=self.tree.yview
        )

        self.tree.configure(
            yscrollcommand=thanh_cuon.set
        )

        self.tree.grid(
            row=0,
            column=0,
            sticky="nsew"
        )

        thanh_cuon.grid(
            row=0,
            column=1,
            sticky="ns"
        )

        self.tree.bind(
            "<Double-1>",
            self.xem_chi_tiet
        )

    # ---------------------------------------------------------
    # TẠO HTML
    # ---------------------------------------------------------

    def _tao_trang_html(self, noi_dung):
        return f"""
<!DOCTYPE html>
<html lang="vi">
<head>
<meta charset="UTF-8">

<style>
    body {{
        margin: 0;
        padding: 24px 28px;
        background: #ffffff;
        color: #273449;
        font-family: Arial, Helvetica, sans-serif;
        font-size: 14px;
        line-height: 1.75;
    }}

    .huit-content {{
        max-width: 100%;
        overflow-wrap: break-word;
    }}

    h1, h2, h3, h4, h5, h6 {{
        color: #174a7e;
        line-height: 1.4;
        margin-top: 22px;
        margin-bottom: 12px;
    }}

    h1 {{ font-size: 23px; }}
    h2 {{ font-size: 20px; }}
    h3 {{ font-size: 17px; }}
    h4, h5, h6 {{ font-size: 15px; }}

    p {{
        margin: 10px 0;
    }}

    a {{
        color: #1769aa;
        text-decoration: none;
    }}

    a:hover {{
        text-decoration: underline;
    }}

    ul, ol {{
        padding-left: 26px;
        margin: 12px 0;
    }}

    li {{
        margin: 5px 0;
    }}

    table {{
        width: 100%;
        border-collapse: collapse;
        margin: 18px 0;
        font-size: 13px;
    }}

    th, td {{
        border: 1px solid #d7e0eb;
        padding: 9px 11px;
        text-align: left;
        vertical-align: top;
    }}

    th {{
        background: #eaf2fb;
        color: #174a7e;
        font-weight: bold;
    }}

    tr:nth-child(even) {{
        background: #f8fafc;
    }}

    img {{
        max-width: 100%;
        height: auto;
    }}

    blockquote {{
        margin: 16px 0;
        padding: 10px 16px;
        border-left: 4px solid #4b86bd;
        background: #f1f6fc;
        color: #475569;
    }}

    hr {{
        border: 0;
        border-top: 1px solid #e2e8f0;
        margin: 22px 0;
    }}

    strong, b {{
        color: #1e3a5f;
    }}

    pre {{
        white-space: pre-wrap;
        overflow-wrap: break-word;
        background: #f1f5f9;
        padding: 12px;
    }}
</style>
</head>

<body>
    <div class="huit-content">
        {noi_dung}
    </div>
</body>
</html>
"""

    # ---------------------------------------------------------
    # TẢI VÀ HIỂN THỊ DỮ LIỆU
    # ---------------------------------------------------------

    def tai_du_lieu(self):
        self.du_lieu = self.scraper.doc_json()
        self.hien_thi_du_lieu(self.du_lieu)

    def hien_thi_du_lieu(self, danh_sach):
        self.du_lieu_hien_thi = list(danh_sach)

        for item in self.tree.get_children():
            self.tree.delete(item)

        for index, item in enumerate(self.du_lieu_hien_thi):
            self.tree.insert(
                "",
                "end",
                iid=str(index),
                values=(
                    index + 1,
                    item.get("ten_hoc_bong", ""),
                    item.get("ngay_cap_nhat", ""),
                )
            )

        so_luong = len(self.du_lieu_hien_thi)

        self.lbl_so_luong.config(
            text=f"{so_luong} học bổng"
        )

        self.lbl_trang_thai.config(
            text=f"Đang hiển thị {so_luong} mục học bổng"
        )

        if so_luong == 0:
            self.lbl_trang_thai.config(
                text="Không tìm thấy học bổng phù hợp."
            )

    # ---------------------------------------------------------
    # TÌM KIẾM
    # ---------------------------------------------------------

    def tim_kiem(self, event=None):
        tu_khoa = self.entry_tim_kiem.get().strip().lower()

        if not tu_khoa:
            ket_qua = self.du_lieu
        else:
            ket_qua = []

            for item in self.du_lieu:
                ten = item.get(
                    "ten_hoc_bong", ""
                ).lower()

                noi_dung = item.get(
                    "noi_dung", ""
                ).lower()

                if tu_khoa in ten or tu_khoa in noi_dung:
                    ket_qua.append(item)

        self.hien_thi_du_lieu(ket_qua)

    def xoa_tim_kiem(self):
        self.entry_tim_kiem.delete(0, "end")
        self.hien_thi_du_lieu(self.du_lieu)

    # ---------------------------------------------------------
    # XEM CHI TIẾT HỌC BỔNG
    # ---------------------------------------------------------

    def xem_chi_tiet(self, event=None):
        dong_duoc_chon = self.tree.identify_row(event.y)

        if not dong_duoc_chon:
            return

        try:
            index = int(dong_duoc_chon)
            item = self.du_lieu_hien_thi[index]
        except (ValueError, IndexError):
            return

        self.tree.selection_set(dong_duoc_chon)

        self._mo_cua_so_chi_tiet(item)

    def _mo_cua_so_chi_tiet(self, item):
        cua_so = tk.Toplevel(self)

        cua_so.title(
            item.get("ten_hoc_bong", "Chi tiết học bổng")
        )

        cua_so.geometry("1050x750")
        cua_so.minsize(750, 500)
        cua_so.configure(bg=self.MAU_NEN)

        khung_chinh = tk.Frame(
            cua_so,
            bg=self.MAU_TRANG
        )

        khung_chinh.pack(
            fill="both",
            expand=True,
            padx=18,
            pady=18
        )

        khung_chinh.rowconfigure(2, weight=1)
        khung_chinh.columnconfigure(0, weight=1)

        # HEADER

        header = tk.Frame(
            khung_chinh,
            bg=self.MAU_XANH
        )

        header.grid(
            row=0,
            column=0,
            sticky="ew"
        )

        tk.Label(
            header,
            text=item.get("ten_hoc_bong", "Chi tiết học bổng"),
            bg=self.MAU_XANH,
            fg="white",
            font=("Segoe UI", 16, "bold"),
            anchor="w",
            justify="left",
            wraplength=850,
        ).pack(
            fill="x",
            padx=20,
            pady=(16, 8)
        )

        ngay = item.get("ngay_cap_nhat", "")

        tk.Label(
            header,
            text=(
                f"Cập nhật: {ngay}"
                if ngay
                else "Thông tin học bổng HUIT"
            ),
            bg=self.MAU_XANH,
            fg="#DCEBFA",
            font=("Segoe UI", 9),
            anchor="w",
        ).pack(
            fill="x",
            padx=20,
            pady=(0, 15)
        )

        # THANH CHỨC NĂNG

        thanh_chuc_nang = tk.Frame(
            khung_chinh,
            bg=self.MAU_TRANG
        )

        thanh_chuc_nang.grid(
            row=1,
            column=0,
            sticky="ew",
            pady=12
        )

        url = item.get("url", "")

        tk.Button(
            thanh_chuc_nang,
            text="Mở trang HUIT ↗",
            command=lambda: webbrowser.open(url) if url else None,
            bg=self.MAU_XANH_NHAT,
            fg=self.MAU_XANH,
            activebackground="#D7E8F8",
            relief="flat",
            cursor="hand2",
            font=("Segoe UI", 9, "bold"),
            padx=14,
            pady=8,
            state="normal" if url else "disabled",
        ).pack(side="left")

        tk.Button(
            thanh_chuc_nang,
            text="Đóng cửa sổ",
            command=cua_so.destroy,
            bg="#E8EEF5",
            fg=self.MAU_XANH,
            activebackground="#D8E5F2",
            relief="flat",
            cursor="hand2",
            font=("Segoe UI", 9, "bold"),
            padx=14,
            pady=8,
        ).pack(side="right")

        # NỘI DUNG HTML

        khung_html = tk.Frame(
            khung_chinh,
            bg=self.MAU_TRANG
        )

        khung_html.grid(
            row=2,
            column=0,
            sticky="nsew"
        )

        html_chi_tiet = HtmlFrame(
            khung_html,
            messages_enabled=False,
            vertical_scrollbar=True,
        )

        html_chi_tiet.pack(
            fill="both",
            expand=True
        )

        noi_dung_html = item.get("noi_dung_html", "")

        if not noi_dung_html:
            noi_dung = escape(
                item.get("noi_dung", "Chưa có nội dung.")
            )

            noi_dung_html = (
                "<div style='white-space: pre-wrap;'>"
                f"{noi_dung}"
                "</div>"
            )

        html = self._tao_trang_html(noi_dung_html)

        html_chi_tiet.load_html(html)

        cua_so.transient(self.winfo_toplevel())
        cua_so.focus_force()

    # ---------------------------------------------------------
    # CẬP NHẬT DỮ LIỆU
    # ---------------------------------------------------------

    def cap_nhat_du_lieu(self):
        if self.dang_cap_nhat:
            return

        self.dang_cap_nhat = True

        self.btn_cap_nhat.config(
            state="disabled",
            text="Đang cập nhật..."
        )

        self.lbl_trang_thai.config(
            text="Đang tải dữ liệu từ website HUIT..."
        )

        luong = threading.Thread(
            target=self._xu_ly_cap_nhat,
            daemon=True
        )

        luong.start()

    def _xu_ly_cap_nhat(self):
        try:
            ket_qua = self.scraper.dong_bo()

            self.after(
                0,
                lambda: self._cap_nhat_hoan_tat(ket_qua)
            )

        except Exception as e:
            self.after(
                0,
                lambda: self._cap_nhat_that_bai(str(e))
            )

    def _cap_nhat_hoan_tat(self, ket_qua):
        self.dang_cap_nhat = False

        self.btn_cap_nhat.config(
            state="normal",
            text="↻  Cập nhật website"
        )

        self.du_lieu = ket_qua.get("du_lieu", [])

        self.entry_tim_kiem.delete(0, "end")

        self.hien_thi_du_lieu(self.du_lieu)

        thong_bao = ket_qua.get(
            "thong_bao",
            "Đã hoàn tất cập nhật."
        )

        danh_sach_loi = ket_qua.get("loi", [])

        if danh_sach_loi:
            thong_bao += (
                f" Có {len(danh_sach_loi)} trang "
                "chưa tải được."
            )

        self.lbl_trang_thai.config(
            text=thong_bao
        )

        if ket_qua.get("thanh_cong"):
            messagebox.showinfo(
                "Cập nhật dữ liệu",
                thong_bao,
                parent=self.winfo_toplevel()
            )
        else:
            messagebox.showwarning(
                "Cập nhật dữ liệu",
                thong_bao,
                parent=self.winfo_toplevel()
            )

    def _cap_nhat_that_bai(self, loi):
        self.dang_cap_nhat = False

        self.btn_cap_nhat.config(
            state="normal",
            text="↻  Cập nhật website"
        )

        self.lbl_trang_thai.config(
            text="Cập nhật dữ liệu không thành công."
        )

        messagebox.showerror(
            "Lỗi cập nhật",
            f"Không thể cập nhật dữ liệu:\n{loi}",
            parent=self.winfo_toplevel()
        )
