"""Module ui/style_chung.py
Cài đặt style ttk dùng chung. Gọi cai_dat_style(widget) ở đầu mỗi trang; gọi nhiều lần vẫn an toàn,
nên trang nào cũng chạy đúng dù SinhVienFrame có được tạo hay không.
"""

from tkinter import ttk

from ui.theme import (FONT, FONT_DAM_NHO, MAU_CHINH, MAU_CHINH_DAM, MAU_CHON, MAU_CHU,
                      MAU_CHU_PHU, MAU_NEN, MAU_NGUY_HIEM, MAU_NGUY_HIEM_DAM, MAU_THE, MAU_VIEN)


def cai_dat_style(master):
    style = ttk.Style(master)
    if style.theme_use() != "clam" and "clam" in style.theme_names():
        style.theme_use("clam")

    style.configure(".", font=FONT, background=MAU_NEN, foreground=MAU_CHU)
    style.configure("Nen.TFrame", background=MAU_NEN)
    style.configure("The.TFrame", background=MAU_THE)
    style.configure("The.TCheckbutton", background=MAU_THE, font=FONT)
    style.map("The.TCheckbutton", background=[("active", MAU_THE)])

    style.configure("TEntry", fieldbackground=MAU_THE, bordercolor=MAU_VIEN,
                    lightcolor=MAU_VIEN, darkcolor=MAU_VIEN, padding=(8, 5))
    style.map("TEntry", bordercolor=[("focus", MAU_CHINH)],
              lightcolor=[("focus", MAU_CHINH)], darkcolor=[("focus", MAU_CHINH)])
    style.configure("TCombobox", fieldbackground=MAU_THE, bordercolor=MAU_VIEN,
                    arrowcolor=MAU_CHU_PHU, padding=(6, 4))
    style.map("TCombobox", fieldbackground=[("readonly", MAU_THE)],
              bordercolor=[("focus", MAU_CHINH)])

    style.configure("TButton", padding=(10, 6), background=MAU_NEN, foreground=MAU_CHU,
                    bordercolor=MAU_VIEN, focusthickness=0, relief="flat")
    style.map("TButton", background=[("active", MAU_VIEN), ("disabled", MAU_NEN)],
              foreground=[("disabled", "#94A3B8")])
    style.configure("Chinh.TButton", background=MAU_CHINH, foreground="white",
                    bordercolor=MAU_CHINH, font=FONT_DAM_NHO)
    style.map("Chinh.TButton", background=[("active", MAU_CHINH_DAM), ("disabled", "#C7D2FE")],
              foreground=[("disabled", "white")])
    style.configure("Xoa.TButton", background=MAU_NGUY_HIEM, foreground="white",
                    bordercolor=MAU_NGUY_HIEM, font=FONT_DAM_NHO)
    style.map("Xoa.TButton", background=[("active", MAU_NGUY_HIEM_DAM), ("disabled", "#FECDD3")],
              foreground=[("disabled", "white")])

    style.configure("Treeview", font=FONT, rowheight=26, background=MAU_THE,
                    fieldbackground=MAU_THE, foreground=MAU_CHU, bordercolor=MAU_THE, relief="flat")
    style.configure("Treeview.Heading", font=FONT_DAM_NHO, background=MAU_THE,
                    foreground=MAU_CHU_PHU, relief="flat", padding=(6, 5))
    style.map("Treeview.Heading", background=[("active", MAU_NEN)])
    style.map("Treeview", background=[("selected", MAU_CHON)], foreground=[("selected", MAU_CHU)])