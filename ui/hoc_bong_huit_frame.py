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
    - Danh sách học bổng bên trái.
    - Nội dung chi tiết HTML bên phải.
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
            rowheight=42,
            borderwidth=0,
            font=("Segoe UI", 10),
        )

        style.configure(
            "HUIT.Treeview.Heading",
            background="#EAF0F7",
            foreground=self.MAU_XANH,
            font=("Segoe UI", 10, "bold"),
            relief="flat",
            padding=(10, 12),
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

        # Khung tổng thể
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

        # ---------------- HEADER ----------------

        header = tk.Frame(
            khung_chinh,
            bg=self.MAU_XANH,
            height=105
        )
        header.pack(fill="x")
        header.pack_propagate(False)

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
        ).pack(anchor="w", pady=(5, 0))

        # ---------------- TOOLBAR ----------------

        toolbar = tk.Frame(
            khung_chinh,
            bg=self.MAU_TRANG,
            highlightbackground=self.MAU_VIEN,
            highlightthickness=1
        )
        toolbar.pack(
            fill="x",
            pady=(14, 14)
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
        ).pack(side="left", padx=(0, 10))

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

        # ---------------- STATUS ----------------

        self.lbl_trang_thai = tk.Label(
            khung_chinh,
            text="",
            bg=self.MAU_NEN,
            fg=self.MAU_PHU,
            font=("Segoe UI", 9),
            anchor="w",
        )
        self.lbl_trang_thai.pack(
            fill="x",
            pady=(0, 8)
        )

        # ---------------- MAIN CONTENT ----------------

        noi_dung = tk.Frame(
            khung_chinh,
            bg=self.MAU_NEN
        )
        noi_dung.pack(
            fill="both",
            expand=True
        )

        noi_dung.columnconfigure(0, weight=2)
        noi_dung.columnconfigure(1, weight=5)
        noi_dung.rowconfigure(0, weight=1)

        self._tao_khung_danh_sach(noi_dung)
        self._tao_khung_chi_tiet(noi_dung)

    # ---------------------------------------------------------
    # DANH SÁCH HỌC BỔNG
    # ---------------------------------------------------------

    def _tao_khung_danh_sach(self, parent):
        khung = tk.Frame(
            parent,
            bg=self.MAU_TRANG,
            highlightbackground=self.MAU_VIEN,
            highlightthickness=1
        )
        khung.grid(
            row=0,
            column=0,
            sticky="nsew",
            padx=(0, 8)
        )

        khung.rowconfigure(1, weight=1)
        khung.columnconfigure(0, weight=1)

        header = tk.Frame(
            khung,
            bg=self.MAU_TRANG
        )
        header.grid(
            row=0,
            column=0,
            sticky="ew",
            padx=16,
            pady=15
        )

        tk.Label(
            header,
            text="Danh sách học bổng",
            bg=self.MAU_TRANG,
            fg=self.MAU_CHU,
            font=("Segoe UI", 12, "bold"),
        ).pack(anchor="w")

        self.lbl_so_luong = tk.Label(
            header,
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
            khung,
            bg=self.MAU_TRANG
        )
        khung_tree.grid(
            row=1,
            column=0,
            sticky="nsew",
            padx=10,
            pady=(0, 12)
        )

        khung_tree.rowconfigure(0, weight=1)
        khung_tree.columnconfigure(0, weight=1)

        self.tree = ttk.Treeview(
            khung_tree,
            columns=("ten", "ngay"),
            show="headings",
            style="HUIT.Treeview",
            selectmode="browse",
        )

        self.tree.heading(
            "ten",
            text="Tên học bổng"
        )
        self.tree.heading(
            "ngay",
            text="Cập nhật"
        )

        self.tree.column(
            "ten",
            width=260,
            minwidth=150,
            anchor="w"
        )
        self.tree.column(
            "ngay",
            width=100,
            minwidth=85,
            anchor="center"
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
            "<<TreeviewSelect>>",
            self.xem_chi_tiet
        )

    # ---------------------------------------------------------
    # KHUNG CHI TIẾT HTML
    # ---------------------------------------------------------

    def _tao_khung_chi_tiet(self, parent):
        khung = tk.Frame(
            parent,
            bg=self.MAU_TRANG,
            highlightbackground=self.MAU_VIEN,
            highlightthickness=1
        )
        khung.grid(
            row=0,
            column=1,
            sticky="nsew",
            padx=(8, 0)
        )

        khung.rowconfigure(1, weight=1)
        khung.columnconfigure(0, weight=1)

        header = tk.Frame(
            khung,
            bg=self.MAU_TRANG
        )
        header.grid(
            row=0,
            column=0,
            sticky="ew",
            padx=18,
            pady=15
        )

        header.columnconfigure(0, weight=1)

        self.lbl_tieu_de_chi_tiet = tk.Label(
            header,
            text="Chi tiết học bổng",
            bg=self.MAU_TRANG,
            fg=self.MAU_CHU,
            font=("Segoe UI", 13, "bold"),
            anchor="w",
            justify="left",
            wraplength=700,
        )
        self.lbl_tieu_de_chi_tiet.grid(
            row=0,
            column=0,
            sticky="ew"
        )

        self.lbl_ngay_cap_nhat = tk.Label(
            header,
            text="Chọn một học bổng để xem nội dung",
            bg=self.MAU_TRANG,
            fg=self.MAU_PHU,
            font=("Segoe UI", 9),
            anchor="w",
        )
        self.lbl_ngay_cap_nhat.grid(
            row=1,
            column=0,
            sticky="w",
            pady=(5, 0)
        )

        self.btn_mo_website = tk.Button(
            header,
            text="Mở trang HUIT ↗",
            command=self.mo_trang_web,
            bg=self.MAU_XANH_NHAT,
            fg=self.MAU_XANH,
            activebackground="#D7E8F8",
            activeforeground=self.MAU_XANH,
            relief="flat",
            cursor="hand2",
            font=("Segoe UI", 9, "bold"),
            padx=13,
            pady=7,
            state="disabled",
        )
        self.btn_mo_website.grid(
            row=0,
            column=1,
            rowspan=2,
            padx=(12, 0)
        )

        # Vùng hiển thị HTML
        khung_html = tk.Frame(
            khung,
            bg=self.MAU_TRANG
        )
        khung_html.grid(
            row=1,
            column=0,
            sticky="nsew",
            padx=10,
            pady=(0, 10)
        )

        self.html_chi_tiet = HtmlFrame(
            khung_html,
            messages_enabled=False,
            vertical_scrollbar=True,
        )
        self.html_chi_tiet.pack(
            fill="both",
            expand=True
        )

        self._hien_thi_html_mac_dinh()

    # ---------------------------------------------------------
    # HTML HIỂN THỊ
    # ---------------------------------------------------------

    def _tao_trang_html(self, noi_dung):
        """
        Bọc HTML lấy từ HUIT trong giao diện hiện đại.

        Phần nội dung gốc vẫn được giữ nguyên.
        CSS chỉ thay đổi cách trình bày.
        """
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

    def _hien_thi_html_mac_dinh(self):
        html = """
        <html>
        <head>
        <meta charset="UTF-8">
        <style>
            body {
                font-family: Arial, sans-serif;
                background: #ffffff;
                color: #64748b;
                text-align: center;
                padding: 70px 20px;
            }
            h2 {
                color: #174a7e;
                font-size: 21px;
            }
            p {
                line-height: 1.7;
                font-size: 14px;
            }
        </style>
        </head>
        <body>
            <h2>Chào mừng đến với mục học bổng HUIT</h2>
            <p>
                Chọn một học bổng trong danh sách bên trái
                để xem thông tin chi tiết.
            </p>
        </body>
        </html>
        """

        self.html_chi_tiet.load_html(html)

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

        self.lbl_tieu_de_chi_tiet.config(
            text="Chi tiết học bổng"
        )
        self.lbl_ngay_cap_nhat.config(
            text="Chọn một học bổng để xem nội dung"
        )
        self.btn_mo_website.config(state="disabled")
        self._hien_thi_html_mac_dinh()

    def xoa_tim_kiem(self):
        self.entry_tim_kiem.delete(0, "end")
        self.hien_thi_du_lieu(self.du_lieu)

    # ---------------------------------------------------------
    # XEM CHI TIẾT
    # ---------------------------------------------------------

    def xem_chi_tiet(self, event=None):
        lua_chon = self.tree.selection()

        if not lua_chon:
            return

        try:
            index = int(lua_chon[0])
            item = self.du_lieu_hien_thi[index]
        except (ValueError, IndexError):
            return

        ten = item.get("ten_hoc_bong", "Chi tiết học bổng")
        ngay = item.get("ngay_cap_nhat", "")
        url = item.get("url", "")

        self.lbl_tieu_de_chi_tiet.config(
            text=ten
        )

        self.lbl_ngay_cap_nhat.config(
            text=(
                f"Cập nhật: {ngay}"
                if ngay
                else "Thông tin học bổng"
            )
        )

        self.btn_mo_website.config(
            state="normal" if url else "disabled"
        )

        noi_dung_html = item.get("noi_dung_html", "")

        # Nếu dữ liệu cũ chưa có HTML, hiển thị văn bản thay thế.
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

        self.html_chi_tiet.load_html(html)

    # ---------------------------------------------------------
    # MỞ WEBSITE
    # ---------------------------------------------------------

    def mo_trang_web(self):
        lua_chon = self.tree.selection()

        if not lua_chon:
            return

        try:
            index = int(lua_chon[0])
            item = self.du_lieu_hien_thi[index]
        except (ValueError, IndexError):
            return

        url = item.get("url", "")

        if url:
            webbrowser.open(url)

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