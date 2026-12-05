"""Kiểm thử thống kê theo quy trình xét duyệt và xuất báo cáo Excel / PDF.

Chạy từ thư mục gốc dự án:  python -m unittest tests.test_bao_cao_hoc_bong -v
Test không ghi vào data/ thật: mọi file dùng thư mục tạm.
"""

import os
import tempfile
import unittest
from datetime import date
from types import SimpleNamespace

from models.hoc_bong import HocBong, HocBongVuotKho
from models.tai_khoan import CAN_BO, HOI_DONG, QUAN_TRI, SINH_VIEN
from services.bao_cao_hoc_bong import BaoCaoHocBong, nhom_ly_do, tach_ly_do_khong_dat
from services.phan_quyen import LoiPhanQuyen
from services.quan_ly_hoc_bong import QuanLyHocBong
from services.quan_ly_sinh_vien import QuanLySinhVien
from services.xet_duyet import XetDuyetHocBong
from services.xuat_bao_cao import LoiXuatBaoCao, xuat_excel, xuat_pdf

try:
    import openpyxl
except ImportError:          # pragma: no cover
    openpyxl = None
try:
    import reportlab  # noqa: F401
except ImportError:          # pragma: no cover
    reportlab = None

TRONG_HAN = date(2026, 1, 10)
HET_HAN = date(2026, 2, 5)
HOM_NAY = date(2026, 12, 5)


def tai_khoan(ten, vai_tro, ho_ten=""):
    return SimpleNamespace(ten_dang_nhap=ten, vai_tro=vai_tro, ma_sv="", hoat_dong=True,
                           ho_ten=ho_ten or ten)


class NenTest(unittest.TestCase):
    """Dựng 8 sinh viên, 3 học bổng; HB01 đã xếp hạng + duyệt 1 + từ chối 1."""

    def setUp(self):
        self.tam = tempfile.TemporaryDirectory()
        self.addCleanup(self.tam.cleanup)
        d = lambda ten: os.path.join(self.tam.name, ten)
        self.thu_muc = self.tam.name
        self.can_bo = tai_khoan("canbo01", CAN_BO, "Cán Bộ")
        self.hoi_dong = tai_khoan("hoidong1", HOI_DONG)
        self.admin = tai_khoan("admin", QUAN_TRI, "Quản trị viên")
        self.sv = QuanLySinhVien(d("sv.json"), nhat_ky=False)
        for r in (("2044240301", "Nguyễn Văn An", "DHKL16A", 3.9, 95),
                  ("2044240302", "Trần Thị Bình", "DHKL16A", 3.5, 88),
                  ("2044240303", "Lê Hoàng Cường", "DHKL16B", 3.8, 92),
                  ("2044240304", "Phạm Minh Dũng", "DHKL16B", 3.3, 81),
                  ("2044240305", "Đặng Khánh Linh", "DHKL16C", 3.7, 90),
                  ("2044240306", "Võ Thanh Hà", "DHKL16C", 2.8, 70),
                  ("2044240307", "Hoàng Quốc Huy", "DHKL16A", 3.65, 91)):
            self.sv.them(*r)
        self.hb = QuanLyHocBong(d("hb.json"), nhat_ky=False)
        self.hb.them_hoc_bong(self.can_bo, HocBong(
            "HB01", "Học bổng khuyến khích", 5_000_000, 3.2, 80, so_suat=2,
            ngay_bat_dau="01/01/2026", ngay_ket_thuc="31/01/2026"))
        self.hb.them_hoc_bong(self.can_bo, HocBongVuotKho(
            "HB02", "Học bổng vượt khó", 3_000_000, 2.5, 65, so_suat=3,
            ngay_bat_dau="01/01/2026", ngay_ket_thuc="31/01/2026", can_minh_chung=True))
        self.hb.them_hoc_bong(self.can_bo, HocBong(
            "HB03", "Học bổng mở", 8_000_000, 3.0, 75, so_suat=2,
            ngay_bat_dau="01/12/2026", ngay_ket_thuc="31/12/2026"))
        self.xet = XetDuyetHocBong(self.sv, self.hb, d("hs.json"))

    def nop_hb01(self):
        for ma, dm in (("2044240301", 8), ("2044240302", 7), ("2044240303", 9),
                       ("2044240304", 6), ("2044240305", 3), ("2044240307", 8)):
            self.xet.nop_ho_so(self.can_bo, ma, "HB01", dm, hom_nay=TRONG_HAN)

    def xep_va_duyet(self):
        self.nop_hb01()
        self.xet.xep_hang(self.can_bo, "HB01", hom_nay=HET_HAN)
        de_xuat = [h for h in self.xet.danh_sach_ho_so if h.trang_thai == "Đề xuất"]
        self.xet.phe_duyet(self.hoi_dong, de_xuat[0].ma_ho_so)
        self.xet.tu_choi(self.hoi_dong, de_xuat[1].ma_ho_so, "Thiếu giấy tờ")

    def tao(self, ma_hb=None):
        return BaoCaoHocBong.tao(self.sv, self.hb, self.xet.danh_sach_ho_so, ma_hb=ma_hb, hom_nay=HOM_NAY)


class TestThongKeQuyTrinh(NenTest):
    def test_01_he_thong_chua_co_ho_so(self):
        bc = self.tao()
        self.assertFalse(bc.co_du_lieu())
        self.assertEqual(bc.tong_quan["tong_ho_so"], 0)
        self.assertEqual(bc.tong_quan["tong_suat"], 7)
        self.assertEqual(bc.trung_tuyen, [])
        self.assertEqual(bc.ly_do_khong_dat, [])

    def test_02_dem_theo_trang_thai_khop_tong(self):
        self.xep_va_duyet()
        t = self.tao().tong_quan
        trang_thai = ("Chờ xét", "Không đạt", "Đề xuất", "Dự bị", "Đã duyệt", "Từ chối")
        self.assertEqual(sum(t[x] for x in trang_thai), t["tong_ho_so"])
        self.assertEqual((t["Đã duyệt"], t["Từ chối"]), (1, 1))

    def test_03_nam_buoc_khop_so_lieu(self):
        self.xep_va_duyet()
        bc = self.tao()
        t = bc.tong_quan
        self.assertEqual([b[0] for b in bc.cac_buoc], ["1", "2", "3", "4", "5"])
        b2 = dict(bc.cac_buoc[1][3])
        self.assertEqual(b2["Không đạt"], t["Không đạt"])
        self.assertEqual(b2["Đạt điều kiện"], t["tong_ho_so"] - t["Không đạt"] - t["Chờ xét"])
        self.assertEqual(dict(bc.cac_buoc[4][3])["Suất đã cấp"], 1)

    def test_04_suat_con_lai_ty_le_va_kinh_phi(self):
        self.xep_va_duyet()
        h = {r["ma_hb"]: r for r in self.tao().theo_hoc_bong}["HB01"]
        self.assertEqual(h["suat_con_lai"], 1)
        self.assertAlmostEqual(h["ty_le_lap_day"], 0.5)
        self.assertEqual(h["kinh_phi_da_duyet"], 5_000_000)
        self.assertEqual(h["kinh_phi_toi_da"], 10_000_000)

    def test_05_buoc_hien_tai_theo_tinh_huong(self):
        self.nop_hb01()
        theo = {r["ma_hb"]: r for r in self.tao().theo_hoc_bong}
        self.assertEqual(theo["HB01"]["buoc_so"], (2, 3))     # đã đóng, còn Chờ xét
        self.assertEqual(theo["HB03"]["buoc_so"], (1,))       # đang mở
        self.assertEqual(theo["HB02"]["buoc_so"], ())         # đã đóng, không có hồ sơ
        self.xet.xep_hang(self.can_bo, "HB01", hom_nay=HET_HAN)
        theo = {r["ma_hb"]: r for r in self.tao().theo_hoc_bong}
        self.assertEqual(theo["HB01"]["buoc_so"], (4,))       # có hồ sơ Đề xuất
        self.xet.phe_duyet(self.hoi_dong, [h for h in self.xet.danh_sach_ho_so
                                           if h.trang_thai == "Đề xuất"][0].ma_ho_so)
        self.xet.phe_duyet(self.hoi_dong, [h for h in self.xet.danh_sach_ho_so
                                           if h.trang_thai == "Đề xuất"][0].ma_ho_so)
        theo = {r["ma_hb"]: r for r in self.tao().theo_hoc_bong}
        self.assertEqual(theo["HB01"]["buoc_so"], (5,))       # đủ suất, có kết quả

    def test_06_hoc_bong_chua_mo(self):
        bc = BaoCaoHocBong.tao(self.sv, self.hb, [], hom_nay=date(2025, 6, 1))
        self.assertTrue(all(r["buoc_hien_tai"] == "Chưa mở" for r in bc.theo_hoc_bong))

    def test_07_loc_theo_mot_hoc_bong(self):
        self.xep_va_duyet()
        bc = self.tao("HB01")
        self.assertEqual(len(bc.theo_hoc_bong), 1)
        self.assertTrue(bc.pham_vi.startswith("HB01"))
        self.assertTrue(all(r["ma_hb"] == "HB01" for r in bc.ho_so))

    def test_08_ma_hoc_bong_khong_ton_tai(self):
        with self.assertRaises(ValueError):
            self.tao("HB99")

    def test_09_xep_hang_va_danh_sach_trung_tuyen(self):
        self.xep_va_duyet()
        bc = self.tao()
        self.assertEqual(len(bc.trung_tuyen), 1)
        self.assertEqual(bc.trung_tuyen[0]["trang_thai"], "Đã duyệt")
        xep = sorted((r for r in bc.ho_so if r["hang"] and r["ma_hb"] == "HB01"), key=lambda r: r["hang"])
        diem = [r["diem_xet"] for r in xep]
        self.assertEqual(diem, sorted(diem, reverse=True))     # hạng 1 điểm cao nhất
        self.assertEqual([r["hang"] for r in xep], list(range(1, len(xep) + 1)))
        self.assertTrue(all(r["trang_thai"] in ("Đề xuất", "Dự bị") for r in bc.cho_duyet))

    def test_10_ly_do_khong_dat_duoc_gom_nhom(self):
        self.nop_hb01()
        self.xet.nop_ho_so(self.can_bo, "2044240306", "HB02", 6, hom_nay=TRONG_HAN, minh_chung="GXN")
        self.xet.xep_hang(self.can_bo, "HB01", hom_nay=HET_HAN)
        ly_do = dict(self.tao().ly_do_khong_dat)
        self.assertEqual(ly_do.get("Có môn dưới điểm tối thiểu"), 1)      # ĐRL/GPA/môn gom theo nhóm
        self.assertNotIn("có môn 3 điểm (< 5)", ly_do)

    def test_11_tach_va_gom_ly_do(self):
        ghi_chu = "Không đạt: ĐRL 79 < 80; chưa cung cấp minh chứng bắt buộc · Điểm xét 70.00/100 (GPA 1)"
        self.assertEqual(tach_ly_do_khong_dat(ghi_chu), ["ĐRL 79 < 80", "chưa cung cấp minh chứng bắt buộc"])
        self.assertEqual(tach_ly_do_khong_dat("Hạng 1 · Điểm xét 90"), [])
        self.assertEqual(nhom_ly_do("GPA 3.1 < 3.2"), "GPA thấp hơn mức tối thiểu")
        self.assertEqual(nhom_ly_do("lý do lạ"), "lý do lạ")

    def test_12_phan_bo_theo_lop(self):
        self.xep_va_duyet()
        lop = {k: (a, b) for k, a, b in self.tao().theo_lop}
        self.assertEqual(sum(a for a, _ in lop.values()), 6)
        self.assertEqual(sum(b for _, b in lop.values()), 1)

    def test_13_sinh_vien_bi_xoa_khoi_danh_sach_van_khong_loi(self):
        self.nop_hb01()
        self.sv.xoa("2044240301")
        r = [x for x in self.tao().ho_so if x["ma_sv"] == "2044240301"][0]
        self.assertIn("không còn", r["ho_ten"])

    def test_14_gia_tri_hoc_bong_doc_lai_tu_json_khong_bi_nhan_10(self):
        for dau_vao in (5_000_000, 5000000.0, "5000000.0", "5.000.000", "5,000,000", "5000000"):
            self.assertEqual(HocBong("X", "T", dau_vao, 3, 50).gia_tri, 5_000_000.0, dau_vao)
        hb2 = QuanLyHocBong(os.path.join(self.thu_muc, "hb.json"), nhat_ky=False)
        self.assertEqual(hb2.tim_hoc_bong("HB01").gia_tri, 5_000_000.0)


@unittest.skipIf(openpyxl is None, "chưa cài openpyxl")
class TestXuatExcel(NenTest):
    def setUp(self):
        super().setUp()
        self.xep_va_duyet()
        self.bc = self.tao()
        self.file = os.path.join(self.thu_muc, "bc.xlsx")

    def test_15_tao_file_nhieu_sheet(self):
        xuat_excel(self.bc, self.file, self.admin)
        wb = openpyxl.load_workbook(self.file)
        self.assertEqual(wb.sheetnames, ["Tổng quan", "Theo học bổng", "Trúng tuyển",
                                         "Chờ hội đồng duyệt", "Hồ sơ chi tiết", "Phân tích"])

    def test_16_dong_tong_la_cong_thuc(self):
        xuat_excel(self.bc, self.file, self.admin)
        ws = openpyxl.load_workbook(self.file)["Theo học bổng"]
        dong_tong = [r for r in ws.iter_rows(values_only=True) if r[0] == "Tổng"][0]
        self.assertTrue(str(dong_tong[4]).startswith("=SUM("))

    def test_17_ho_so_chi_tiet_du_so_dong(self):
        xuat_excel(self.bc, self.file, self.admin)
        ws = openpyxl.load_workbook(self.file)["Hồ sơ chi tiết"]
        ma = [r[0] for r in ws.iter_rows(min_row=6, values_only=True) if r[0]]
        self.assertEqual(len(ma), self.bc.tong_quan["tong_ho_so"])

    def test_18_tu_them_duoi_xlsx(self):
        ket_qua = xuat_excel(self.bc, os.path.join(self.thu_muc, "baocao"), self.admin)
        self.assertTrue(ket_qua.endswith(".xlsx") and os.path.isfile(ket_qua))

    def test_19_sinh_vien_khong_co_quyen_xuat(self):
        sv = tai_khoan("sv1", SINH_VIEN)
        with self.assertRaises(LoiPhanQuyen):
            xuat_excel(self.bc, self.file, sv)
        self.assertFalse(os.path.exists(self.file))

    def test_20_thu_muc_khong_ton_tai(self):
        with self.assertRaises(LoiXuatBaoCao):
            xuat_excel(self.bc, os.path.join(self.thu_muc, "khong_co", "a.xlsx"), self.admin)

    def test_21_ten_file_trong(self):
        with self.assertRaises(LoiXuatBaoCao):
            xuat_excel(self.bc, "  ", self.admin)

    def test_22_he_thong_rong_van_xuat_duoc(self):
        trong = BaoCaoHocBong.tao(self.sv, self.hb, [], hom_nay=HOM_NAY)
        self.assertTrue(os.path.isfile(xuat_excel(trong, self.file, self.admin)))

    def test_23_ghi_nhat_ky(self):
        from services.nhat_ky import NhatKy
        nk = NhatKy(os.path.join(self.thu_muc, "nk.log"))
        xuat_excel(self.bc, self.file, self.admin, nk)
        with open(os.path.join(self.thu_muc, "nk.log"), encoding="utf-8") as f:
            self.assertIn("XUAT_EXCEL", f.read())


@unittest.skipIf(reportlab is None, "chưa cài reportlab")
class TestXuatPdf(NenTest):
    def test_24_tao_pdf_hop_le(self):
        self.xep_va_duyet()
        file = os.path.join(self.thu_muc, "bc.pdf")
        xuat_pdf(self.tao(), file, self.admin)
        with open(file, "rb") as f:
            noi_dung = f.read()
        self.assertTrue(noi_dung.startswith(b"%PDF"))
        self.assertGreater(len(noi_dung), 5000)

    def test_25_pdf_he_thong_rong_va_theo_mot_hoc_bong(self):
        file = os.path.join(self.thu_muc, "r.pdf")
        xuat_pdf(self.tao(), file, self.admin)
        xuat_pdf(self.tao("HB01"), file, self.admin)
        self.assertTrue(os.path.isfile(file))

    def test_26_pdf_khong_co_quyen(self):
        with self.assertRaises(LoiPhanQuyen):
            xuat_pdf(self.tao(), os.path.join(self.thu_muc, "x.pdf"), tai_khoan("sv1", SINH_VIEN))


if __name__ == "__main__":
    unittest.main()
