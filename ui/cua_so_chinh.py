
"""Module ui/cua_so_chinh.py
Người phụ trách: Nguyễn Thị Đông Phương - 2044240275

Cửa sổ chính dùng chung cho toàn hệ thống quản lý học bổng:
- Thanh bên trái: điều hướng giữa các chức năng.
- Vùng nội dung: mỗi chức năng là một trang (Frame) riêng.
- Các trang sinh viên, hồ sơ, học bổng, phân quyền và báo cáo được nhúng trong cửa sổ này.
- Danh mục và thao tác được lọc theo vai trò của tài khoản đã đăng nhập.

Chạy: python -m ui.cua_so_chinh
"""

import tkinter as tk
from tkinter import messagebox

from models.tai_khoan import QUAN_TRI, CAN_BO, HOI_DONG, SINH_VIEN
from models.ho_so_hoc_bong import HoSoHocBong as HS
from services.phan_quyen import co_quyen
from services.luu_tru_json import LoiFileError
from services.quan_ly_hoc_bong import QuanLyHocBong
from services.quan_ly_sinh_vien import QuanLySinhVien
from services.xet_duyet import XetDuyetHocBong
from services.quan_ly_tai_khoan import QuanLyTaiKhoan

from ui.bao_cao_frame import BaoCaoFrame
from ui.cua_so_thong_ke import CuaSoThongKe
from ui.duyet_hoc_bong_frame import DuyetHocBongFrame
from ui.hoc_bong_frame import HocBongFrame
from ui.ho_so_frame import HoSoFrame
from ui.phan_quyen_frame import PhanQuyenFrame
from ui.score_meter import ScoreMeter
from ui.sinh_vien_frame import SinhVienFrame
from ui.tai_khoan_frame import TaiKhoanFrame
from ui.hoc_bong_huit_frame import HocBongHUITFrame
from ui.dang_nhap import dang_nhap
from ui.theme import (
    FONT,
    FONT_DAM_NHO,
    FONT_HO,
    FONT_NHAN_NHO,
    FONT_NHO,
    FONT_TIEU_DE,
    FONT_TIEU_DE_THE,
    KHOANG,
    MAU_BEN_CHU,
    MAU_BEN_HOVER,
    MAU_BEN_NEN,
    MAU_CHAM_MENU,
    MAU_CHINH,
    MAU_CHU,
    MAU_CHU_PHU,
    MAU_HEADER,
    MAU_HEADER_PHU,
    MAU_HONG,
    MAU_HONG_NHAT,
    MAU_NEN,
    MAU_THE,
    MAU_VIEN,
    tao_the,
)
from ui.thanh_phan_dep import (LOP, TEN_NHOM, MucMenu, NutBo, hcn_bo_tron, ve_gradient,
                               ve_logo, ve_ngoi_sao)

RONG_THANH_BEN = 244


DANH_MUC = (
    ("tong_quan", "Tổng quan", None),
    ("hoc_bong_huit", "Thông tin học bổng HUIT", "xem_hoc_bong"),
    ("tai_khoan_cua_toi", "Tài khoản của tôi", None),
    ("sinh_vien", "Sinh viên", "xem_sinh_vien"),
    ("ho_so", "Hồ sơ học bổng", "xem_ho_so"),
    ("duyet_hoc_bong", "Xét duyệt học bổng", "xem_bao_cao"),
    ("hoc_bong", "Học bổng", "xem_hoc_bong"),
    ("phan_quyen", "Quản lý tài khoản", "quan_ly_tai_khoan"),
    ("bao_cao", "Báo cáo", "xem_bao_cao"),
)


class CuaSoChinh(tk.Tk):
    """Cửa sổ chính của hệ thống."""

    def __init__(self, ql=None, tai_khoan=None, ql_hb=None, xet=None, ql_tk=None):
        super().__init__()

        self.title("Hệ thống quản lý học bổng")
        self.geometry("1040x760")
        self.minsize(960, 640)
        self.configure(bg=MAU_NEN)
        self.columnconfigure(1, weight=1)
        self.rowconfigure(0, weight=1)

        self.dang_xuat_requested = False
        self.protocol("WM_DELETE_WINDOW", self._dong_cua_so)

        self.ql = QuanLySinhVien() if ql is None else ql
        self.ql_hb = QuanLyHocBong() if ql_hb is None else ql_hb
        self.xet = XetDuyetHocBong(self.ql, self.ql_hb) if xet is None else xet
        self.ql_tk = ql_tk
        self.tai_khoan = tai_khoan

        self.duoc_chinh_sua = co_quyen(tai_khoan, "sua_sinh_vien")

        if self.tai_khoan is not None:
            self.ql.tai_khoan = tai_khoan
            self.ql.nguoi_dung = tai_khoan.ten_dang_nhap

        if self.ql_tk is not None:
            self.ql_tk.ql_sv = self.ql

        self._trang = {}
        self._nut_menu = {}
        self._cs_thong_ke = None
        self._khoa_hien_tai = None

        self._tao_thanh_ben()
        self._tao_vung_noi_dung()
        self._tao_cac_trang()
        self.chon_trang("tong_quan")

        self.bind("<F5>", lambda _e: self._tai_lai())
        self.bind("<Control-f>", self._tim_sinh_vien)

        try:
            self.state("zoomed")
        except tk.TclError:
            pass

    # ------------------------------------------------------------------
    # THANH BÊN
    # ------------------------------------------------------------------

    def _tao_thanh_ben(self):
        # Viền phải mảnh tách thanh bên khỏi nội dung
        khung_ngoai = tk.Frame(self, bg=MAU_VIEN, width=RONG_THANH_BEN + 1)
        khung_ngoai.grid(row=0, column=0, sticky="ns")
        khung_ngoai.grid_propagate(False)
        khung_ngoai.pack_propagate(False)
        thanh = tk.Frame(khung_ngoai, bg=MAU_BEN_NEN)
        thanh.pack(side="left", fill="both", expand=True)

        # Đầu thanh bên: nền gradient + logo + tên hệ thống + nhãn nhóm
        dau = tk.Canvas(thanh, width=RONG_THANH_BEN, height=112, highlightthickness=0, bd=0)
        dau.pack(fill="x")
        ve_gradient(dau, RONG_THANH_BEN, 112, "#8E63F2", "#F58FC0")
        dau.create_oval(RONG_THANH_BEN - 60, -40, RONG_THANH_BEN + 30, 50, fill="#A37CF5", outline="")
        dau.create_oval(-30, 70, 50, 150, fill="#B684F3", outline="")
        ve_ngoi_sao(dau, RONG_THANH_BEN - 28, 78, 6, "#FFF3FA")
        ve_logo(dau, 44, 40, 22)
        dau.create_text(76, 33, text="QUẢN LÝ", anchor="w", fill="white", font=(FONT_HO, 11, "bold"))
        dau.create_text(76, 51, text="HỌC BỔNG", anchor="w", fill="white", font=(FONT_HO, 11, "bold"))
        hcn_bo_tron(dau, 20, 76, 148, 98, 11, fill="white", outline="")
        dau.create_text(84, 87, text=f"{TEN_NHOM}  •  {LOP}", fill=MAU_CHINH, font=(FONT_HO, 8, "bold"))

        menu = tk.Frame(thanh, bg=MAU_BEN_NEN)
        menu.pack(fill="x", padx=12, pady=(14, 0))
        menu.columnconfigure(0, weight=1)
        tk.Label(menu, text="MENU", bg=MAU_BEN_NEN, fg="#A99BCF", font=FONT_NHAN_NHO, anchor="w").grid(
            row=0, column=0, sticky="ew", padx=10, pady=(0, 6))

        hang = 1
        for khoa, nhan, _quyen in DANH_MUC:
            if not self._duoc_mo(khoa):
                continue
            nut = MucMenu(
                menu, nhan, MAU_CHAM_MENU[(hang - 1) % len(MAU_CHAM_MENU)],
                lambda k=khoa: self.chon_trang(k),
                nen=MAU_BEN_NEN, mau_chu=MAU_BEN_CHU, mau_hover=MAU_BEN_HOVER, mau_chon=MAU_CHINH,
            )
            nut.grid(row=hang, column=0, sticky="ew", pady=2)
            self._nut_menu[khoa] = nut
            hang += 1

        # Cuối thanh bên: thẻ người dùng + đăng xuất
        chan = tk.Frame(thanh, bg=MAU_BEN_NEN)
        chan.pack(side="bottom", fill="x", padx=12, pady=(0, 14))

        ten = "Chưa đăng nhập" if self.tai_khoan is None else self.tai_khoan.ho_ten
        vai_tro = "" if self.tai_khoan is None else self.tai_khoan.nhan_vai_tro
        the = tk.Canvas(chan, height=62, bg=MAU_BEN_NEN, highlightthickness=0, bd=0)
        the.pack(fill="x")

        def ve_the(_e=None):
            the.delete("all")
            w = the.winfo_width()
            hcn_bo_tron(the, 1, 1, w - 1, 61, 18, fill="white", outline=MAU_VIEN)
            the.create_oval(12, 12, 48, 48, fill=MAU_HONG, outline="")
            chu_cai = (ten.split()[-1][0] if ten.split() else "?").upper()
            the.create_text(30, 30, text=chu_cai, fill="white", font=(FONT_HO, 13, "bold"))
            the.create_text(58, 24, text=ten if len(ten) <= 20 else ten[:19] + "…", anchor="w",
                            fill=MAU_CHU, font=FONT_DAM_NHO)
            the.create_text(58, 42, text=vai_tro, anchor="w", fill=MAU_CHU_PHU, font=FONT_NHO)

        the.bind("<Configure>", ve_the)
        NutBo(chan, "Đăng xuất", command=self._dang_xuat, bg=MAU_HONG_NHAT, bg_hover="#FFD3E4",
              fg="#D6366F", nen=MAU_BEN_NEN, cao=38, ban_kinh=19).pack(fill="x", pady=(8, 0))

    def _dang_xuat(self):
        if not messagebox.askyesno(
            "Đăng xuất",
            "Bạn có muốn đăng xuất và quay lại màn hình đăng nhập không?",
            parent=self,
        ):
            return

        self.dang_xuat_requested = True
        self.destroy()

    def _dong_cua_so(self):
        """Đóng cửa sổ chính là thoát ứng dụng."""
        self.dang_xuat_requested = False
        self.destroy()

    # ------------------------------------------------------------------
    # VÙNG NỘI DUNG VÀ CÁC TRANG
    # ------------------------------------------------------------------

    def _duoc_mo(self, khoa):
        quyen = next(
            (q for k, _nhan, q in DANH_MUC if k == khoa),
            None,
        )

        if quyen is None:
            return True

        if khoa == "phan_quyen" and self.ql_tk is None:
            return False

        if khoa == "tai_khoan_cua_toi" and self.ql_tk is None:
            return False

        return co_quyen(self.tai_khoan, quyen)

    def _tao_vung_noi_dung(self):
        self.vung = tk.Frame(self, bg=MAU_NEN)
        self.vung.grid(
            row=0,
            column=1,
            sticky="nsew",
            padx=KHOANG * 3,
            pady=KHOANG * 3,
        )

        self.vung.columnconfigure(0, weight=1)
        self.vung.rowconfigure(0, weight=1)

        for khoa, _nhan, _quyen in DANH_MUC:
            if not self._duoc_mo(khoa):
                continue

            khung = tk.Frame(self.vung, bg=MAU_NEN)
            khung.grid(row=0, column=0, sticky="nsew")
            khung.columnconfigure(0, weight=1)
            khung.rowconfigure(0, weight=1)

            self._trang[khoa] = khung

    def _tao_cac_trang(self):
        self._xay_tong_quan(self._trang["tong_quan"])

        if "tai_khoan_cua_toi" in self._trang:
            self.tai_khoan_ca_nhan = TaiKhoanFrame(
                self._trang["tai_khoan_cua_toi"],
                self.ql_tk,
                self.tai_khoan,
            )
            self.tai_khoan_ca_nhan.grid(
                row=0, column=0, sticky="nsew"
            )

        if "sinh_vien" in self._trang:
            self.sv = SinhVienFrame(
                self._trang["sinh_vien"],
                self.ql,
                kiem_tra_rang_buoc=self.xet.co_ho_so_sinh_vien,
                duoc_chinh_sua=self.duoc_chinh_sua,
            )
            self.sv.grid(row=0, column=0, sticky="nsew")

        if "ho_so" in self._trang:
            self.ho_so = HoSoFrame(
                self._trang["ho_so"],
                self.xet,
                self.ql_hb,
                self.ql,
                self.tai_khoan,
            )
            self.ho_so.grid(row=0, column=0, sticky="nsew")

        if "duyet_hoc_bong" in self._trang:
            self.duyet_hoc_bong = DuyetHocBongFrame(
                self._trang["duyet_hoc_bong"],
                self.xet,
                self.ql_hb,
                self.ql,
                self.tai_khoan,
                mo_ho_so=lambda: self.chon_trang("ho_so"),
            )
            self.duyet_hoc_bong.grid(
                row=0, column=0, sticky="nsew"
            )

        if "hoc_bong_huit" in self._trang:
            self.hoc_bong_huit = HocBongHUITFrame(
                self._trang["hoc_bong_huit"]
            )
            self.hoc_bong_huit.grid(
                row=0, column=0, sticky="nsew"
            )

        if "hoc_bong" in self._trang:
            self.hoc_bong = HocBongFrame(
                self._trang["hoc_bong"],
                self.ql_hb,
                self.xet,
                self.tai_khoan,
            )
            self.hoc_bong.grid(row=0, column=0, sticky="nsew")

        if "phan_quyen" in self._trang:
            self.phan_quyen = PhanQuyenFrame(
                self._trang["phan_quyen"],
                self.ql_tk,
                self.tai_khoan,
            )
            self.phan_quyen.grid(
                row=0, column=0, sticky="nsew"
            )

        if "bao_cao" in self._trang:
            self.bao_cao = BaoCaoFrame(
                self._trang["bao_cao"],
                self.ql,
                self.ql_hb,
                self.xet,
                self.tai_khoan,
            )
            self.bao_cao.grid(
                row=0, column=0, sticky="nsew"
            )

    def chon_trang(self, khoa):
        """Hiện trang có khóa tương ứng."""
        if khoa not in self._trang:
            messagebox.showwarning(
                "Không có quyền truy cập",
                "Vai trò hiện tại không được phép mở chức năng này.",
                parent=self,
            )
            return False

        self._trang[khoa].tkraise()
        self._khoa_hien_tai = khoa

        for k, nut in self._nut_menu.items():
            dang_chon = k == khoa
            nut.dat_chon(dang_chon)

        if khoa == "tong_quan":
            self._lam_moi_tong_quan()
        else:
            self._lam_moi_trang(khoa)

        return True

    def _tai_lai(self):
        if self._khoa_hien_tai == "tong_quan":
            self.ql.tai_du_lieu()
            self._lam_moi_tong_quan()
        elif self._khoa_hien_tai:
            self._lam_moi_trang(self._khoa_hien_tai)

    def _lam_moi_trang(self, khoa):
        if khoa == "tai_khoan_cua_toi":
            self.tai_khoan_ca_nhan.lam_moi()
        elif khoa == "hoc_bong_huit":
            self.hoc_bong_huit.tai_du_lieu()
        elif khoa == "sinh_vien":
            self.sv.lam_moi_du_lieu()
        elif khoa == "ho_so":
            self.ho_so.lam_moi()
        elif khoa == "duyet_hoc_bong":
            self.duyet_hoc_bong.lam_moi()
        elif khoa == "hoc_bong":
            self.hoc_bong.lam_moi()
        elif khoa == "phan_quyen":
            self.phan_quyen.lam_moi()
        elif khoa == "bao_cao":
            self.bao_cao.lam_moi()

    def _tim_sinh_vien(self, _event=None):
        if "sinh_vien" not in self._trang:
            return

        self.chon_trang("sinh_vien")
        self.sv.o_tu_khoa.focus_set()

    # ------------------------------------------------------------------
    # TRANG TỔNG QUAN
    # ------------------------------------------------------------------

    def _xay_tong_quan(self, khung):
        """Tạo dashboard riêng cho từng vai trò."""
        the = tao_the(khung)
        the.grid(row=0, column=0, sticky="nsew")
        the.columnconfigure(0, weight=1)
        the.rowconfigure(0, weight=1)

        # Tạo vùng cuộn cho trang Tổng quan
        vung_cuon = tk.Frame(the, bg=MAU_THE)
        vung_cuon.grid(row=0, column=0, sticky="nsew")
        vung_cuon.columnconfigure(0, weight=1)
        vung_cuon.rowconfigure(0, weight=1)

        canvas = tk.Canvas(
            vung_cuon,
            bg=MAU_THE,
            highlightthickness=0,
            borderwidth=0
        )
        canvas.grid(row=0, column=0, sticky="nsew")

        thanh_cuon = tk.Scrollbar(
            vung_cuon,
            orient="vertical",
            command=canvas.yview
        )
        thanh_cuon.grid(row=0, column=1, sticky="ns")

        canvas.configure(yscrollcommand=thanh_cuon.set)

        khung_noi_dung = tk.Frame(canvas, bg=MAU_THE)

        cua_so_noi_dung = canvas.create_window(
            (0, 0),
            window=khung_noi_dung,
            anchor="nw"
        )

        def cap_nhat_vung_cuon(_event=None):
            canvas.configure(scrollregion=canvas.bbox("all"))

        def cap_nhat_chieu_rong(event):
            canvas.itemconfigure(
                cua_so_noi_dung,
                width=event.width
            )

        khung_noi_dung.bind(
            "<Configure>",
            cap_nhat_vung_cuon
        )

        canvas.bind(
            "<Configure>",
            cap_nhat_chieu_rong
        )

        # Cuộn bằng con lăn chuột trên Windows
        def cuon_trang(event):
            canvas.yview_scroll(
                int(-event.delta / 120),
                "units"
            )
            return "break"

        def bat_cuon(_event=None):
            canvas.bind_all("<MouseWheel>", cuon_trang)

        def tat_cuon(_event=None):
            canvas.unbind_all("<MouseWheel>")

        canvas.bind("<Enter>", bat_cuon)
        canvas.bind("<Leave>", tat_cuon)

        # Hỗ trợ cuộn trên Linux
        canvas.bind(
            "<Button-4>",
            lambda _e: canvas.yview_scroll(-1, "units")
        )
        canvas.bind(
            "<Button-5>",
            lambda _e: canvas.yview_scroll(1, "units")
        )

        noi = tk.Frame(khung_noi_dung, bg=MAU_THE)
        noi.pack(
            fill="both",
            expand=True,
            padx=26,
            pady=22
        )
        noi.columnconfigure(0, weight=1)

        tai_khoan = self.tai_khoan
        vai_tro = tai_khoan.vai_tro if tai_khoan else None
        ten = tai_khoan.ho_ten if tai_khoan else "bạn"

        self._the_tong_quan = {}
        self.var_tong_quan = tk.StringVar(value="")
        self._dong_do_diem = {}

        # ==============================================================
        # QUẢN TRỊ VIÊN
        # ==============================================================

        if vai_tro == QUAN_TRI:
            self._tao_dau_trang(
                noi,
                "DASHBOARD QUẢN TRỊ",
                f"Xin chào, {ten}!",
                "Theo dõi và quản lý toàn bộ hoạt động của hệ thống.",
            )

            self._tao_tieu_de_muc(
                noi,
                "TỔNG QUAN HỆ THỐNG",
                3,
            )

            self._tao_nhom_chi_so(
                noi,
                [
                    ("Tổng sinh viên", "0", "Sinh Viên", "#2563EB"),
                    ("Tổng học bổng", "0", "Học Bổng", "#7C3AED"),
                    ("Tổng hồ sơ", "0", "Hồ Sơ", "#D97706"),
                    ("Hồ sơ đã duyệt", "0", "Đã Duyệt", "#059669"),
                ],
                so_cot=4,
                dong=4,
            )

            khung_quan_ly = self._tao_khu_vuc(
                noi,
                "QUẢN LÝ HỆ THỐNG",
                "Truy cập nhanh các chức năng quản trị",
                5,
            )

            self._tao_nut_tong_quan(
                khung_quan_ly,
                [
                    (
                        "sinh_vien",
                        "Quản lý sinh viên",
                        "Theo dõi danh sách sinh viên",
                        "Sinh Viên",
                    ),
                    (
                        "hoc_bong",
                        "Quản lý học bổng",
                        "Quản lý chương trình học bổng",
                        "Học Bổng",
                    ),
                    (
                        "phan_quyen",
                        "Quản lý tài khoản",
                        "Tài khoản và phân quyền",
                        "Tài Khoản",
                    ),
                    (
                        "bao_cao",
                        "Báo cáo thống kê",
                        "Xem tình hình toàn hệ thống",
                        "Báo Cáo",
                    ),
                ],
            )

        # ==============================================================
        # CÁN BỘ CÔNG TÁC SINH VIÊN
        # ==============================================================

        elif vai_tro == CAN_BO:
            self._tao_dau_trang(
                noi,
                "DASHBOARD CÁN BỘ CTSV",
                f"Chào mừng, {ten}!",
                "Không gian theo dõi sinh viên và xử lý nghiệp vụ học bổng.",
            )

            self._tao_tieu_de_muc(
                noi,
                "TÌNH HÌNH NGHIỆP VỤ",
                3,
            )

            self._tao_nhom_chi_so(
                noi,
                [
                    ("Tổng sinh viên", "0", "Sinh Viên", "#2563EB"),
                    ("Tổng học bổng", "0", "Học Bổng", "#7C3AED"),
                    ("Hồ sơ chờ xét", "0", "Chờ Xét", "#D97706"),
                    ("Hồ sơ đề xuất", "0", "Đề Xuất", "#059669"),
                ],
                so_cot=4,
                dong=4,
            )
            khung_cong_viec = self._tao_khu_vuc(
                noi,
                "TRUNG TÂM CÔNG VIỆC",
                "Các chức năng thường dùng trong quá trình xử lý hồ sơ",
                5,
            )

            self._tao_nut_tong_quan(
                khung_cong_viec,
                [
                    (
                        "sinh_vien",
                        "Quản lý sinh viên",
                        "Tra cứu và cập nhật thông tin",
                        "Sinh Viên",
                    ),
                    (
                        "ho_so",
                        "Hồ sơ học bổng",
                        "Theo dõi hồ sơ đăng ký",
                        "Hồ Sơ",
                    ),
                    (
                        "hoc_bong",
                        "Quản lý học bổng",
                        "Thông tin và chỉ tiêu học bổng",
                        "Học Bổng",
                    ),
                    (
                        "duyet_hoc_bong",
                        "Xếp hạng hồ sơ",
                        "Thực hiện nghiệp vụ xét duyệt",
                        "Xét Duyêt",
                    ),
                    (
                        "bao_cao",
                        "Báo cáo",
                        "Theo dõi số liệu và kết quả",
                        "Báo cáo",
                    ),
                ],
            )

        # ==============================================================
        # HỘI ĐỒNG XÉT DUYỆT
        # ==============================================================

        elif vai_tro == HOI_DONG:
            self._tao_dau_trang(
                noi,
                "DASHBOARD HỘI ĐỒNG",
                f"Kính chào, {ten}!",
                "Theo dõi hồ sơ được đề xuất và kết quả phê duyệt học bổng.",
            )

            self._tao_tieu_de_muc(
                noi,
                "TÌNH HÌNH XÉT DUYỆT",
                3,
            )

            khung_ket_qua = tk.Frame(
                noi,
                bg=MAU_THE,
            )
            khung_ket_qua.grid(
                row=4,
                column=0,
                sticky="nsew",
            )

            khung_ket_qua.columnconfigure(0, weight=2)
            khung_ket_qua.columnconfigure(1, weight=3)

            the_cho_duyet = tk.Frame(
                khung_ket_qua,
                bg="#EFF6FF",
                padx=22,
                pady=20,
            )
            the_cho_duyet.grid(
                row=0,
                column=0,
                sticky="nsew",
                padx=(0, 8),
            )

            tk.Label(
                the_cho_duyet,
                text="HỒ SƠ CHỜ DUYỆT",
                bg="#EFF6FF",
                fg="#1D4ED8",
                font=FONT_DAM_NHO,
                anchor="w",
            ).pack(anchor="w")

            self._the_tong_quan["Hồ sơ chờ duyệt"] = tk.StringVar(
                value="0"
            )

            tk.Label(
                the_cho_duyet,
                textvariable=self._the_tong_quan["Hồ sơ chờ duyệt"],
                bg="#EFF6FF",
                fg="#1D4ED8",
                font=("Segoe UI", 34, "bold"),
                anchor="w",
            ).pack(anchor="w", pady=(12, 5))

            tk.Label(
                the_cho_duyet,
                text="Hồ sơ cần Hội đồng xem xét",
                bg="#EFF6FF",
                fg="#64748B",
                font=FONT_NHO,
                anchor="w",
            ).pack(anchor="w")

            khung_phu = tk.Frame(
                khung_ket_qua,
                bg=MAU_THE,
            )
            khung_phu.grid(
                row=0,
                column=1,
                sticky="nsew",
                padx=(8, 0),
            )
            khung_phu.columnconfigure(0, weight=1)

            self._tao_nhom_chi_so(
                khung_phu,
                [
                    ("Hồ sơ đã duyệt", "0", "Đã Duyệt", "#059669"),
                    ("Hồ sơ từ chối", "0", "Từ Chối", "#DC2626"),
                    ("Hồ sơ dự bị", "0", "Dự Bị", "#D97706"),
                ],
                so_cot=1,
                dong=0,
            )

            khung_chuc_nang = self._tao_khu_vuc(
                noi,
                "KHÔNG GIAN XÉT DUYỆT",
                "Truy cập các chức năng dành cho Hội đồng",
                5,
            )

            self._tao_nut_tong_quan(
                khung_chuc_nang,
                [
                    (
                        "duyet_hoc_bong",
                        "Xét duyệt học bổng",
                        "Xem và quyết định hồ sơ",
                        "Xét Duyệt",
                    ),
                    (
                        "ho_so",
                        "Tra cứu hồ sơ",
                        "Xem thông tin hồ sơ học bổng",
                        "Hồ Sơ",
                    ),
                    (
                        "bao_cao",
                        "Báo cáo kết quả",
                        "Theo dõi kết quả xét duyệt",
                        "Báo Cáo",
                    ),
                ],
            )

        # ==============================================================
        # SINH VIÊN
        # ==============================================================

        elif vai_tro == SINH_VIEN:
            self._tao_dau_trang(
                noi,
                "KHÔNG GIAN SINH VIÊN",
                f"Xin chào, {ten}!",
                "Theo dõi kết quả học tập và hành trình học bổng của bạn.",
            )

            self._tao_tieu_de_muc(
                noi,
                "KẾT QUẢ HỌC TẬP",
                3,
            )

            self._tao_bieu_do_diem_ca_nhan(noi)

            self._tao_tieu_de_muc(
                noi,
                "HỒ SƠ HỌC BỔNG CỦA BẠN",
                5,
            )

            self._tao_nhom_chi_so(
                noi,
                [
                    ("Tổng hồ sơ của bạn", "0", "Hồ Sơ", "#2563EB"),
                    ("Hồ sơ đã duyệt", "0", "Đã Duyệt", "#059669"),
                    ("Hồ sơ đang xét", "0", "Đang Xét", "#D97706"),
                    (
                        "Hồ sơ không đạt hoặc từ chối",
                        "0",
                        "Từ Chối",
                        "#DC2626",
                    ),
                ],
                so_cot=4,
                dong=6,
            )

            khung_tien_ich = self._tao_khu_vuc(
                noi,
                "TIỆN ÍCH SINH VIÊN",
                "Các chức năng bạn có thể sử dụng",
                7,
            )

            self._tao_nut_tong_quan(
                khung_tien_ich,
                [
                    (
                        "hoc_bong_huit",
                        "Học bổng HUIT",
                        "Tìm hiểu chính sách học bổng",
                        "Thông tin học bổng",
                    ),
                    (
                        "hoc_bong",
                        "Danh sách học bổng",
                        "Xem các học bổng hiện có",
                        "Danh sách học bổng",
                    ),
                    (
                        "ho_so",
                        "Hồ sơ của tôi",
                        "Theo dõi hồ sơ đã đăng ký",
                        "Hồ Sơ",
                    ),
                    (
                        "tai_khoan_cua_toi",
                        "Tài khoản của tôi",
                        "Xem thông tin tài khoản",
                        "Tài Khoản",
                    ),
                ],
            )

        else:
            tk.Label(
                noi,
                text="Vui lòng đăng nhập để xem thông tin tổng quan.",
                bg=MAU_THE,
                fg=MAU_CHU,
                font=FONT,
            ).grid(row=0, column=0, sticky="w")

    # ------------------------------------------------------------------
    # CÁC THÀNH PHẦN DÙNG CHUNG CHO DASHBOARD
    # ------------------------------------------------------------------

    def _tao_dau_trang(self, noi, nhan, loi_chao, mo_ta):
        """Tạo tiêu đề và dòng thông tin có thể cập nhật."""
        dau = tk.Frame(
            noi,
            bg=MAU_THE,
        )
        dau.grid(
            row=0,
            column=0,
            sticky="ew",
            pady=(0, 18),
        )
        dau.columnconfigure(0, weight=1)

        tk.Label(
            dau,
            text=nhan,
            bg=MAU_THE,
            fg=MAU_CHINH,
            font=FONT_DAM_NHO,
            anchor="w",
        ).grid(
            row=0,
            column=0,
            sticky="ew",
        )

        tk.Label(
            dau,
            text=loi_chao,
            bg=MAU_THE,
            fg=MAU_CHU,
            font=FONT_TIEU_DE,
            anchor="w",
        ).grid(
            row=1,
            column=0,
            sticky="ew",
            pady=(5, 3),
        )

        self.var_tong_quan.set(mo_ta)

        tk.Label(
            dau,
            textvariable=self.var_tong_quan,
            bg=MAU_THE,
            fg=MAU_CHU_PHU,
            font=FONT,
            anchor="w",
            wraplength=750,
        ).grid(
            row=2,
            column=0,
            sticky="ew",
        )

    def _tao_tieu_de_muc(self, noi, noi_dung, dong):
        """Tạo tiêu đề cho từng khu vực."""
        tk.Label(
            noi,
            text=noi_dung,
            bg=MAU_THE,
            fg=MAU_CHU,
            font=FONT_DAM_NHO,
            anchor="w",
        ).grid(
            row=dong,
            column=0,
            sticky="ew",
            pady=(8, 10),
        )

    def _tao_khu_vuc(self, noi, tieu_de, mo_ta, dong):
        """Tạo khung chức năng có tiêu đề và mô tả."""
        khung = tk.Frame(
            noi,
            bg="#F8FAFC",
            padx=18,
            pady=16,
            highlightbackground="#E2E8F0",
            highlightthickness=1,
        )
        khung.grid(
            row=dong,
            column=0,
            sticky="ew",
            pady=(20, 0),
        )

        tk.Label(
            khung,
            text=tieu_de,
            bg="#F8FAFC",
            fg=MAU_CHU,
            font=FONT_DAM_NHO,
            anchor="w",
        ).pack(anchor="w")

        tk.Label(
            khung,
            text=mo_ta,
            bg="#F8FAFC",
            fg=MAU_CHU_PHU,
            font=FONT_NHO,
            anchor="w",
        ).pack(
            anchor="w",
            pady=(3, 12),
        )

        return khung

    def _tao_nhom_chi_so(self, noi, danh_sach, so_cot=4, dong=0):
        """Tạo các thẻ thống kê có màu nhấn và số liệu lớn."""
        khung = tk.Frame(
            noi,
            bg=MAU_THE,
        )
        khung.grid(
            row=dong,
            column=0,
            sticky="ew",
        )

        for cot in range(so_cot):
            khung.columnconfigure(cot, weight=1)

        for i, (ten, _gia_tri, bieu_tuong, mau) in enumerate(danh_sach):
            hang = i // so_cot
            cot = i % so_cot

            vien = tk.Frame(
                khung,
                bg="#E2E8F0",
                padx=1,
                pady=1,
            )
            vien.grid(
                row=hang,
                column=cot,
                sticky="nsew",
                padx=5,
                pady=5,
            )

            the_nho = tk.Frame(
                vien,
                bg="#FFFFFF",
                padx=12,
                pady=13,
            )
            the_nho.pack(
                fill="both",
                expand=True,
            )

            tk.Frame(
                the_nho,
                bg=mau,
                height=4,
            ).pack(
                fill="x",
                pady=(0, 10),
            )

            hang_dau = tk.Frame(
                the_nho,
                bg="#FFFFFF",
            )
            hang_dau.pack(fill="x")

            tk.Label(
                hang_dau,
                text=bieu_tuong,
                bg=mau,
                fg="#FFFFFF",
                font=("Segoe UI", 9, "bold"),
                padx=7,
                pady=4,
            ).pack(side="left")

            tk.Label(
                the_nho,
                text=ten,
                bg="#FFFFFF",
                fg="#64748B",
                font=FONT_NHO,
                anchor="w",
                wraplength=180,
                justify="left",
            ).pack(
                anchor="w",
                pady=(9, 2),
            )

            bien_dem = tk.StringVar(value="0")
            self._the_tong_quan[ten] = bien_dem

            tk.Label(
                the_nho,
                textvariable=bien_dem,
                bg="#FFFFFF",
                fg="#0F172A",
                font=("Segoe UI", 23, "bold"),
                anchor="w",
            ).pack(anchor="w")

    def _tao_nut_tong_quan(self, noi, danh_sach):
        """Tạo các thẻ chức năng và chỉ hiển thị trang có quyền truy cập."""
        khung = tk.Frame(
            noi,
            bg="#F8FAFC",
        )
        khung.pack(fill="x")

        khung.columnconfigure(0, weight=1)
        khung.columnconfigure(1, weight=1)

        danh_sach_hien_thi = [
            muc for muc in danh_sach
            if muc[0] in self._trang
        ]

        for i, (khoa, tieu_de, mo_ta, bieu_tuong) in enumerate(
            danh_sach_hien_thi
        ):
            cot = i % 2
            hang = i // 2

            nut = tk.Frame(
                khung,
                bg="#FFFFFF",
                highlightbackground="#E2E8F0",
                highlightthickness=1,
                padx=12,
                pady=12,
                cursor="hand2",
            )
            nut.grid(
                row=hang,
                column=cot,
                sticky="nsew",
                padx=5,
                pady=5,
            )

            tk.Label(
                nut,
                text=bieu_tuong,
                bg="#DBEAFE",
                fg="#1D4ED8",
                font=("Segoe UI", 12, "bold"),
                padx=9,
                pady=6,
            ).pack(anchor="w")

            tk.Label(
                nut,
                text=tieu_de,
                bg="#FFFFFF",
                fg="#0F172A",
                font=FONT_DAM_NHO,
                anchor="w",
                wraplength=300,
                justify="left",
            ).pack(
                anchor="w",
                pady=(9, 2)
            )

            tk.Label(
                nut,
                text=mo_ta,
                bg="#FFFFFF",
                fg="#64748B",
                font=FONT_NHO,
                anchor="w",
                wraplength=260,
                justify="left",
            ).pack(anchor="w")

            for thanh_phan in (nut, *nut.winfo_children()):
                thanh_phan.bind(
                    "<Button-1>",
                    lambda _e, k=khoa: self.chon_trang(k),
                )

    # ------------------------------------------------------------------
    # ĐIỂM CÁ NHÂN CỦA SINH VIÊN
    # ------------------------------------------------------------------

    def _tao_bieu_do_diem_ca_nhan(self, noi):
        """Tạo hai thẻ điểm GPA và điểm rèn luyện."""
        the = tk.Frame(
            noi,
            bg=MAU_THE,
        )
        the.grid(
            row=4,
            column=0,
            sticky="ew",
            pady=(0, 18),
        )

        the.columnconfigure(0, weight=1)
        the.columnconfigure(1, weight=1)

        self.var_gpa_ca_nhan = tk.StringVar(value="—")
        self.var_gpa_xep_loai = tk.StringVar(value="")
        self.var_drl_ca_nhan = tk.StringVar(value="—")
        self.var_drl_xep_loai = tk.StringVar(value="")

        cac_diem = (
            (
                "GPA TÍCH LŨY",
                "Thang điểm 4.0",
                self.var_gpa_ca_nhan,
                self.var_gpa_xep_loai,
                4.0,
                "#2563EB",
                "GPA tích lũy",
            ),
            (
                "ĐIỂM RÈN LUYỆN",
                "Thang điểm 100",
                self.var_drl_ca_nhan,
                self.var_drl_xep_loai,
                100.0,
                "#059669",
                "Điểm rèn luyện",
            ),
        )

        self._dong_do_diem = {}

        for cot, (
            ten,
            thang,
            var_gia_tri,
            var_xep_loai,
            toi_da,
            mau,
            khoa,
        ) in enumerate(cac_diem):

            khung = tk.Frame(
                the,
                bg="#FFFFFF",
                padx=16,
                pady=14,
                highlightbackground="#E2E8F0",
                highlightthickness=1,
            )
            khung.grid(
                row=0,
                column=cot,
                sticky="nsew",
                padx=(0 if cot == 0 else 8, 0),
            )

            tk.Label(
                khung,
                text=ten,
                bg="#FFFFFF",
                fg=MAU_CHU,
                font=FONT_DAM_NHO,
                anchor="w",
            ).pack(anchor="w")

            tk.Label(
                khung,
                text=thang,
                bg="#FFFFFF",
                fg=MAU_CHU_PHU,
                font=FONT_NHO,
                anchor="w",
            ).pack(
                anchor="w",
                pady=(3, 7),
            )

            tk.Label(
                khung,
                textvariable=var_gia_tri,
                bg="#FFFFFF",
                fg=mau,
                font=("Segoe UI", 23, "bold"),
                anchor="w",
            ).pack(anchor="w")

            meter = ScoreMeter(
                khung,
                toi_da=toi_da,
                nen="#FFFFFF",
                width=300,
                height=22,
            )
            meter.pack(
                fill="x",
                pady=(8, 6),
            )

            tk.Label(
                khung,
                textvariable=var_xep_loai,
                bg="#FFFFFF",
                fg=MAU_CHU_PHU,
                font=FONT_NHO,
                anchor="w",
            ).pack(anchor="w")

            self._dong_do_diem[khoa] = meter

    # ------------------------------------------------------------------
    # CẬP NHẬT DỮ LIỆU TỔNG QUAN
    # ------------------------------------------------------------------


    def _lam_moi_tong_quan(self):
        """Cập nhật số liệu theo vai trò đang đăng nhập."""
        tai_khoan = self.tai_khoan

        ds_ho_so = self.xet.danh_sach_ho_so

        def dem_trang_thai(ds, trang_thai):
            return sum(
                hs.trang_thai == trang_thai
                for hs in ds
            )

        # SINH VIÊN
        # Xử lý riêng trước, không lấy danh sách toàn bộ sinh viên.
        if tai_khoan is not None and tai_khoan.vai_tro == SINH_VIEN:
            ds_ca_nhan = [
                hs for hs in ds_ho_so
                if hs.ma_sv == tai_khoan.ma_sv
            ]

            sv = self.ql.lay_theo_ma(tai_khoan.ma_sv)

            if sv is None:
                self.var_tong_quan.set(
                    "Chưa tìm thấy thông tin sinh viên của bạn."
                )

                self.var_gpa_ca_nhan.set("—")
                self.var_gpa_xep_loai.set("")
                self.var_drl_ca_nhan.set("—")
                self.var_drl_xep_loai.set("")

                self._dong_do_diem["GPA tích lũy"].dat_gia_tri(None)
                self._dong_do_diem["Điểm rèn luyện"].dat_gia_tri(None)

            else:
                self.var_tong_quan.set(
                    f"Mã SV: {sv.ma_sv}   •   Lớp: {sv.lop}"
                )

                self.var_gpa_ca_nhan.set(
                    f"{sv.gpa:.2f} / 4.00"
                )
                self.var_gpa_xep_loai.set(
                    f"Xếp loại học lực: {sv.xep_loai_hoc_luc()}"
                )

                self.var_drl_ca_nhan.set(
                    f"{sv.diem_ren_luyen:.1f} / 100"
                )
                self.var_drl_xep_loai.set(
                    f"Xếp loại rèn luyện: {sv.xep_loai_ren_luyen()}"
                )

                self._dong_do_diem["GPA tích lũy"].dat_gia_tri(sv.gpa)
                self._dong_do_diem["Điểm rèn luyện"].dat_gia_tri(
                    sv.diem_ren_luyen
                )

            self._the_tong_quan["Tổng hồ sơ của bạn"].set(
                str(len(ds_ca_nhan))
            )

            self._the_tong_quan["Hồ sơ đã duyệt"].set(
                str(dem_trang_thai(ds_ca_nhan, HS.DA_DUYET))
            )

            dang_xet = (
                dem_trang_thai(ds_ca_nhan, HS.CHO_XET)
                + dem_trang_thai(ds_ca_nhan, HS.DE_XUAT)
                + dem_trang_thai(ds_ca_nhan, HS.DU_BI)
            )

            self._the_tong_quan["Hồ sơ đang xét"].set(
                str(dang_xet)
            )

            khong_dat = (
                dem_trang_thai(ds_ca_nhan, HS.KHONG_DAT)
                + dem_trang_thai(ds_ca_nhan, HS.TU_CHOI)
            )

            self._the_tong_quan[
                "Hồ sơ không đạt hoặc từ chối"
            ].set(str(khong_dat))

            return

        # Các vai trò quản lý mới lấy danh sách toàn bộ dữ liệu.
        ds_sinh_vien = self.ql.danh_sach()
        ds_hoc_bong = self.ql_hb.danh_sach

        # QUẢN TRỊ VIÊN
        if tai_khoan is not None and tai_khoan.vai_tro == QUAN_TRI:
            self.var_tong_quan.set(
                "Theo dõi và quản lý toàn bộ hoạt động của hệ thống."
            )

            self._the_tong_quan["Tổng sinh viên"].set(
                str(len(ds_sinh_vien))
            )
            self._the_tong_quan["Tổng học bổng"].set(
                str(len(ds_hoc_bong))
            )
            self._the_tong_quan["Tổng hồ sơ"].set(
                str(len(ds_ho_so))
            )
            self._the_tong_quan["Hồ sơ đã duyệt"].set(
                str(dem_trang_thai(ds_ho_so, HS.DA_DUYET))
            )

        # CÁN BỘ CTSV
        elif tai_khoan is not None and tai_khoan.vai_tro == CAN_BO:
            self.var_tong_quan.set(
                "Theo dõi sinh viên, học bổng và tiến độ xử lý hồ sơ."
            )

            self._the_tong_quan["Tổng sinh viên"].set(
                str(len(ds_sinh_vien))
            )
            self._the_tong_quan["Tổng học bổng"].set(
                str(len(ds_hoc_bong))
            )
            self._the_tong_quan["Hồ sơ chờ xét"].set(
                str(dem_trang_thai(ds_ho_so, HS.CHO_XET))
            )
            self._the_tong_quan["Hồ sơ đề xuất"].set(
                str(dem_trang_thai(ds_ho_so, HS.DE_XUAT))
            )

        # HỘI ĐỒNG DUYỆT
        elif tai_khoan is not None and tai_khoan.vai_tro == HOI_DONG:
            self.var_tong_quan.set(
                "Theo dõi hồ sơ được đề xuất và kết quả phê duyệt."
            )

            self._the_tong_quan["Hồ sơ chờ duyệt"].set(
                str(dem_trang_thai(ds_ho_so, HS.DE_XUAT))
            )
            self._the_tong_quan["Hồ sơ đã duyệt"].set(
                str(dem_trang_thai(ds_ho_so, HS.DA_DUYET))
            )
            self._the_tong_quan["Hồ sơ từ chối"].set(
                str(dem_trang_thai(ds_ho_so, HS.TU_CHOI))
            )
            self._the_tong_quan["Hồ sơ dự bị"].set(
                str(dem_trang_thai(ds_ho_so, HS.DU_BI))
            )

        else:
            self.var_tong_quan.set(
                "Vui lòng đăng nhập để xem thông tin tổng quan."
            )


    # ------------------------------------------------------------------
    # CỬA SỔ THỐNG KÊ
    # ------------------------------------------------------------------

    def mo_thong_ke(self):
        if not co_quyen(self.tai_khoan, "xem_bao_cao"):
            messagebox.showwarning(
                "Không có quyền",
                "Bạn không có quyền xem báo cáo.",
                parent=self,
            )
            return

        if (
            self._cs_thong_ke is not None
            and self._cs_thong_ke.winfo_exists()
        ):
            self._cs_thong_ke.lam_moi()
            self._cs_thong_ke.lift()
            return

        self._cs_thong_ke = CuaSoThongKe(self, self.ql)

    # ------------------------------------------------------------------

    def report_callback_exception(self, exc, val, tb):
        messagebox.showerror(
            "Đã xảy ra lỗi",
            f"{val}\n\nỨng dụng vẫn tiếp tục chạy.",
            parent=self,
        )


def main():
    try:
        # Dùng chung các service giữa trang giao diện và đăng nhập.
        ql = QuanLySinhVien()
        ql_hb = QuanLyHocBong()
        xet = XetDuyetHocBong(ql, ql_hb)
        ql_tk = QuanLyTaiKhoan(ql_sv=ql)

        while True:
            tai_khoan = dang_nhap(ql_tk)

            if tai_khoan is None:
                return

            ql.tai_khoan = tai_khoan
            ql.nguoi_dung = tai_khoan.ten_dang_nhap

            cua_so = CuaSoChinh(
                ql=ql,
                tai_khoan=tai_khoan,
                ql_hb=ql_hb,
                xet=xet,
                ql_tk=ql_tk,
            )

            cua_so.mainloop()

            if not cua_so.dang_xuat_requested:
                return

            # Đưa service về trạng thái trước khi có user mới.
            ql.tai_khoan = None
            ql.nguoi_dung = "system"

    except (LoiFileError, ValueError, KeyError) as e:
        goc = tk.Tk()
        goc.withdraw()

        messagebox.showerror(
            "Không khởi động được ứng dụng",
            f"{e}\n\nỨng dụng sẽ đóng để tránh ghi đè dữ liệu.",
        )

        goc.destroy()


if __name__ == "__main__":
    main()
