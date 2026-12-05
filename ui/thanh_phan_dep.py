"""Module ui/thanh_phan_dep.py
Các thành phần giao diện "dễ thương" dùng chung: nền gradient, khối bo tròn,
logo mũ tốt nghiệp, nút bo tròn, ô nhập có viền đổi màu khi focus.
Chỉ dùng tkinter thuần, không cần thêm thư viện hay ảnh ngoài.
"""

import tkinter as tk

from ui.theme import (FONT, FONT_DAM_NHO, FONT_HO, FONT_NHO, MAU_CHINH, MAU_CHINH_DAM,
                      MAU_CHU, MAU_CHU_PHU, MAU_HONG, MAU_THE, MAU_VIEN)

# ---- Thông tin nhóm thực hiện (lấy từ phan_cong_nhiem_vu.md) ----
TEN_NHOM = "Nhóm 08"
LOP = "Python 06"
THANH_VIEN = (
    ("Trương Thị Thảo Vân", "2044240433", "Trưởng nhóm"),
    ("Nguyễn Thị Đông Phương", "2044240275", "Quản lý sinh viên"),
    ("Lê Đức Tuyên", "2044240415", "Quản lý học bổng"),
    ("Cao Nguyễn Quỳnh Như", "2044240238", "Hồ sơ & xét duyệt"),
)


def tron_mau(mau_a, mau_b, t):
    """Trộn hai màu hex theo tỉ lệ t (0 -> a, 1 -> b)."""
    a = [int(mau_a[i:i + 2], 16) for i in (1, 3, 5)]
    b = [int(mau_b[i:i + 2], 16) for i in (1, 3, 5)]
    return "#%02X%02X%02X" % tuple(round(x + (y - x) * t) for x, y in zip(a, b))


def ve_gradient(canvas, rong, cao, mau_tren, mau_duoi, tag="nen"):
    """Tô nền chuyển màu theo chiều dọc."""
    for i in range(cao):
        canvas.create_line(0, i, rong, i, fill=tron_mau(mau_tren, mau_duoi, i / max(cao - 1, 1)), tags=tag)
    canvas.tag_lower(tag)


def hcn_bo_tron(canvas, x1, y1, x2, y2, r=14, **kw):
    """Hình chữ nhật bo góc (dùng polygon smooth)."""
    r = min(r, (x2 - x1) / 2, (y2 - y1) / 2)
    pts = [x1 + r, y1, x2 - r, y1, x2, y1, x2, y1 + r, x2, y2 - r, x2, y2,
           x2 - r, y2, x1 + r, y2, x1, y2, x1, y2 - r, x1, y1 + r, x1, y1]
    return canvas.create_polygon(pts, smooth=True, **kw)


def ve_ngoi_sao(canvas, cx, cy, r, mau, **kw):
    """Ngôi sao 4 cánh lấp lánh."""
    k = r * 0.28
    pts = [cx, cy - r, cx + k, cy - k, cx + r, cy, cx + k, cy + k,
           cx, cy + r, cx - k, cy + k, cx - r, cy, cx - k, cy - k]
    return canvas.create_polygon(pts, fill=mau, outline="", **kw)


def ve_logo(canvas, cx, cy, r, nen=MAU_THE, mau=MAU_CHINH, mau_phu=MAU_HONG):
    """Logo tròn có mũ cử nhân và tua hồng."""
    canvas.create_oval(cx - r, cy - r, cx + r, cy + r, fill=nen, outline="")
    k = r / 36
    # thân mũ
    canvas.create_polygon(cx - 14 * k, cy - 2 * k, cx - 14 * k, cy + 10 * k,
                          cx, cy + 17 * k, cx + 14 * k, cy + 10 * k, cx + 14 * k, cy - 2 * k,
                          fill=tron_mau(mau, "#FFFFFF", 0.25), outline="")
    # mặt mũ
    canvas.create_polygon(cx, cy - 18 * k, cx + 26 * k, cy - 6 * k, cx, cy + 6 * k, cx - 26 * k, cy - 6 * k,
                          fill=mau, outline="")
    # tua
    canvas.create_line(cx + 20 * k, cy - 4 * k, cx + 20 * k, cy + 9 * k, fill=mau_phu, width=max(3, int(3 * k)))
    canvas.create_oval(cx + 16 * k, cy + 8 * k, cx + 24 * k, cy + 16 * k, fill=mau_phu, outline="")
    # nút trên mũ
    canvas.create_oval(cx - 2.5 * k, cy - 8.5 * k, cx + 2.5 * k, cy - 3.5 * k, fill=mau_phu, outline="")


class NutBo(tk.Canvas):
    """Nút bo tròn kiểu viên thuốc, đổi màu khi rê chuột."""

    def __init__(self, master, text, command=None, bg=MAU_CHINH, bg_hover=MAU_CHINH_DAM, fg="white",
                 nen=MAU_THE, font=(FONT_HO, 10, "bold"), cao=42, ban_kinh=21, **kw):
        super().__init__(master, height=cao, bg=nen, highlightthickness=0, bd=0, cursor="hand2", **kw)
        self._text, self._cmd, self._bg, self._hv, self._fg = text, command, bg, bg_hover, fg
        self._font, self._r, self._cur = font, ban_kinh, bg
        self.bind("<Configure>", lambda _e: self._ve())
        self.bind("<Enter>", lambda _e: self._doi(self._hv))
        self.bind("<Leave>", lambda _e: self._doi(self._bg))
        self.bind("<ButtonRelease-1>", self._bam)

    def _doi(self, mau):
        self._cur = mau
        self._ve()

    def _ve(self):
        self.delete("all")
        w, h = self.winfo_width(), self.winfo_height()
        hcn_bo_tron(self, 1, 1, w - 1, h - 1, self._r, fill=self._cur, outline=self._cur)
        self.create_text(w / 2, h / 2, text=self._text, fill=self._fg, font=self._font)

    def _bam(self, e):
        if self._cmd and 0 <= e.x <= self.winfo_width() and 0 <= e.y <= self.winfo_height():
            self._cmd()


class OBo(tk.Frame):
    """Ô nhập có nhãn nhỏ phía trên, viền mảnh đổi màu tím khi đang nhập, tuỳ chọn nút Hiện/Ẩn mật khẩu."""

    def __init__(self, master, nhan, bien, an=False, chi_doc=False, nen=MAU_THE):
        super().__init__(master, bg=nen)
        self.columnconfigure(0, weight=1)
        tk.Label(self, text=nhan, bg=nen, fg=MAU_CHU_PHU, font=FONT_DAM_NHO, anchor="w").grid(
            row=0, column=0, sticky="ew", pady=(0, 3))
        self._khung = tk.Frame(self, bg=MAU_THE if not chi_doc else "#F5F1FC",
                               highlightbackground=MAU_VIEN, highlightcolor=MAU_CHINH, highlightthickness=1)
        self._khung.grid(row=1, column=0, sticky="ew")
        self._khung.columnconfigure(0, weight=1)
        self._an = an
        self.entry = tk.Entry(self._khung, textvariable=bien, font=FONT, bd=0, relief="flat", highlightthickness=0,
                              bg=self._khung["bg"], fg=MAU_CHU, insertbackground=MAU_CHINH,
                              show="•" if an else "", readonlybackground="#F5F1FC",
                              state="readonly" if chi_doc else "normal")
        self.entry.grid(row=0, column=0, sticky="ew", padx=(12, 6), ipady=7)
        if an:
            self._nut = tk.Label(self._khung, text="Hiện", bg=self._khung["bg"], fg=MAU_CHINH,
                                 font=FONT_NHO, cursor="hand2", padx=10)
            self._nut.grid(row=0, column=1)
            self._nut.bind("<Button-1>", self._chuyen)
        self.entry.bind("<FocusIn>", lambda _e: self._khung.configure(highlightbackground=MAU_CHINH, highlightthickness=2))
        self.entry.bind("<FocusOut>", lambda _e: self._khung.configure(highlightbackground=MAU_VIEN, highlightthickness=1))

    def _chuyen(self, _e=None):
        hien = self.entry.cget("show") != ""
        self.entry.configure(show="" if hien else "•")
        self._nut.configure(text="Hiện" if hien else "Ẩn")

    def focus_set(self):
        self.entry.focus_set()


def can_giua(cua_so, rong, cao):
    """Đặt cửa sổ giữa màn hình."""
    cua_so.update_idletasks()
    x = max((cua_so.winfo_screenwidth() - rong) // 2, 0)
    y = max((cua_so.winfo_screenheight() - cao) // 2 - 20, 0)
    cua_so.geometry(f"{rong}x{cao}+{x}+{y}")


def ve_bang_nhom(canvas, x, y, rong, nen, chu, chu_phu, hien_mssv=True):
    """Vẽ thẻ 'Nhóm 08' liệt kê thành viên lên canvas (dùng ở trang đăng nhập)."""
    cao = 58 + len(THANH_VIEN) * 44
    hcn_bo_tron(canvas, x, y, x + rong, y + cao, 18, fill=nen, outline="")
    canvas.create_text(x + 18, y + 22, text="NHÓM THỰC HIỆN", anchor="w", fill=chu_phu,
                       font=(FONT_HO, 8, "bold"))
    chip_w = 62
    hcn_bo_tron(canvas, x + rong - chip_w - 14, y + 11, x + rong - 14, y + 33, 11, fill=MAU_HONG, outline="")
    canvas.create_text(x + rong - 14 - chip_w / 2, y + 22, text="NHÓM 08", fill="white",
                       font=(FONT_HO, 8, "bold"))
    mau_avt = ("#FF8FB8", "#8CC8FF", "#7ADBC0", "#FFC46B")
    for i, (ten, mssv, vt) in enumerate(THANH_VIEN):
        cy = y + 62 + i * 44
        canvas.create_oval(x + 16, cy - 15, x + 46, cy + 15, fill=mau_avt[i % 4], outline="")
        canvas.create_text(x + 31, cy, text=ten.split()[-1][0], fill="white", font=(FONT_HO, 11, "bold"))
        canvas.create_text(x + 58, cy - 8, text=ten, anchor="w", fill=chu, font=(FONT_HO, 10, "bold"))
        canvas.create_text(x + 58, cy + 8, text=f"{vt}" + (f"  •  {mssv}" if hien_mssv else ""),
                           anchor="w", fill=chu_phu, font=(FONT_HO, 8))
    return cao


class MucMenu(tk.Canvas):
    """Một mục menu thanh bên: chấm màu + chữ, viên thuốc tím khi được chọn, đổi nền nhẹ khi rê chuột."""

    def __init__(self, master, text, mau_cham, command, nen, mau_chu, mau_hover, mau_chon=MAU_CHINH, cao=40):
        super().__init__(master, height=cao, bg=nen, highlightthickness=0, bd=0, cursor="hand2")
        self._text, self._cham, self._cmd = text, mau_cham, command
        self._chu, self._hover, self._chon_mau = mau_chu, mau_hover, mau_chon
        self._dang_chon = False
        self._dang_hover = False
        self.bind("<Configure>", lambda _e: self._ve())
        self.bind("<Enter>", lambda _e: self._doi_hover(True))
        self.bind("<Leave>", lambda _e: self._doi_hover(False))
        self.bind("<ButtonRelease-1>", lambda _e: self._cmd())

    def _doi_hover(self, v):
        self._dang_hover = v
        self._ve()

    def dat_chon(self, v):
        self._dang_chon = v
        self._ve()

    def _ve(self):
        self.delete("all")
        w, h = self.winfo_width(), self.winfo_height()
        if self._dang_chon:
            hcn_bo_tron(self, 2, 1, w - 2, h - 1, 16, fill=self._chon_mau, outline="")
            self.create_oval(18, h / 2 - 5, 28, h / 2 + 5, fill="white", outline="")
            self.create_text(42, h / 2, text=self._text, anchor="w", fill="white", font=(FONT_HO, 10, "bold"))
        else:
            if self._dang_hover:
                hcn_bo_tron(self, 2, 1, w - 2, h - 1, 16, fill=self._hover, outline="")
            self.create_oval(18, h / 2 - 5, 28, h / 2 + 5, fill=self._cham, outline="")
            self.create_text(42, h / 2, text=self._text, anchor="w", fill=self._chu, font=FONT)
