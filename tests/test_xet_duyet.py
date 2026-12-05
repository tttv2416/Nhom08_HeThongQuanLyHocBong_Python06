
import csv
import json
import os
import tempfile
import unittest
from datetime import date
from types import SimpleNamespace

from models.hoc_bong import HocBong, HocBongVuotKho, tao_hoc_bong
from models.ho_so_hoc_bong import HoSoHocBong as HS
from models.tai_khoan import CAN_BO, HOI_DONG
from services.quan_ly_hoc_bong import QuanLyHocBong
from services.quan_ly_sinh_vien import QuanLySinhVien
from services.xet_duyet import XetDuyetHocBong
from services.xuat_ket_qua_hoc_bong import xuat_danh_sach_trung_tuyen


TRONG_HAN = date(2026, 1, 15)
HET_HAN = date(2026, 2, 1)


def tai_khoan(ten, vai_tro):
    return SimpleNamespace(
        ten_dang_nhap=ten, vai_tro=vai_tro, ma_sv="", hoat_dong=True
    )


class TestXetDuyet(unittest.TestCase):

    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)

        duong_dan = lambda ten: os.path.join(self.temp.name, ten)

        self.can_bo = tai_khoan("canbo01", CAN_BO)
        self.hoi_dong = tai_khoan("hoidong1", HOI_DONG)

        self.sv = QuanLySinhVien(duong_dan("sv.json"), nhat_ky=False)
        self.sv.them("2044240301", "Nguyễn An", "KDL16A", 3.9, 60)
        self.sv.them("2044240302", "Trần Bình", "KDL16A", 3.5, 100)
        self.sv.them("2044240303", "Lê Cường", "KDL16A", 3.8, 95)

        self.hb = QuanLyHocBong(duong_dan("hb.json"), nhat_ky=False)

        hoc_bong = HocBong(
            "HB01", "Học bổng khuyến khích", 5_000_000, 3.0, 50,
            so_suat=1, loai="Học bổng học tập",
            ngay_bat_dau="01/01/2026", ngay_ket_thuc="31/01/2026",
            trong_so_gpa=60, trong_so_ren_luyen=25, trong_so_mon=15,
        )

        self.hb.them_hoc_bong(self.can_bo, hoc_bong)

        self.duong_dan_hs = duong_dan("hs.json")
        self.xet = XetDuyetHocBong(
            self.sv, self.hb, self.duong_dan_hs
        )

    def nop(self, ma_sv, diem_mon, minh_chung=""):
        return self.xet.nop_ho_so(
            self.can_bo, ma_sv, "HB01", diem_mon,
            "Đăng ký học bổng",
            hom_nay=TRONG_HAN,
            minh_chung=minh_chung,
        )

    def test_diem_trong_so_xep_hang_khac_thu_tu_gpa(self):
        an = self.nop("2044240301", 6)
        binh = self.nop("2044240302", 8)
        cuong = self.nop("2044240303", 4)

        dat = self.xet.xep_hang(
            self.can_bo, "HB01", hom_nay=HET_HAN
        )

        self.assertEqual(
            [hs.ma_ho_so for hs in dat],
            [binh.ma_ho_so, an.ma_ho_so]
        )
        self.assertEqual(binh.trang_thai, HS.DE_XUAT)
        self.assertEqual(an.trang_thai, HS.DU_BI)
        self.assertEqual(cuong.trang_thai, HS.KHONG_DAT)
        self.assertAlmostEqual(binh.diem_xet, 89.5)

        self.assertEqual(binh.chi_tiet_diem, {
            "GPA": 52.5,
            "Điểm rèn luyện": 25.0,
            "Môn thấp nhất": 12.0,
        })

        self.assertIn("Hạng 1", binh.ghi_chu)
        self.assertIn("Không đạt", cuong.ghi_chu)

    def test_khong_xep_hang_truoc_khi_dong(self):
        self.nop("2044240301", 8)

        with self.assertRaisesRegex(ValueError, "sau khi đã hết hạn"):
            self.xet.xep_hang(
                self.can_bo, "HB01", hom_nay=TRONG_HAN
            )

    def test_luu_va_doc_lai_diem_xet_trong_json(self):
        hs = self.nop("2044240302", 8)

        self.xet.xep_hang(
            self.can_bo, "HB01", hom_nay=HET_HAN
        )

        doc_lai = XetDuyetHocBong(
            self.sv, self.hb, self.duong_dan_hs
        )

        self.assertEqual(
            doc_lai.tim_ho_so(hs.ma_ho_so).diem_xet, 89.5
        )
        self.assertEqual(
            doc_lai.tim_ho_so(hs.ma_ho_so).chi_tiet_diem["GPA"],
            52.5
        )

    def test_lam_moi_doc_lai_trang_thai_tu_json(self):
        hs = self.nop("2044240302", 8)

        with open(self.duong_dan_hs, encoding="utf-8") as tep:
            du_lieu = json.load(tep)

        du_lieu[0]["ghi_chu"] = "được cập nhật từ JSON"

        with open(self.duong_dan_hs, "w", encoding="utf-8") as tep:
            json.dump(du_lieu, tep, ensure_ascii=False)

        self.xet.doc_du_lieu()

        self.assertEqual(
            self.xet.tim_ho_so(hs.ma_ho_so).ghi_chu,
            "được cập nhật từ JSON"
        )

    def test_ho_so_cu_tuong_thich_va_loai_vuot_kho_ke_thua(self):
        hb = HocBong.from_dict({
            "ma_hoc_bong": "HB03",
            "ten_hoc_bong": "Học bổng vượt khó",
            "gia_tri": 2_000_000,
            "gpa_toi_thieu": 2.0,
            "diem_ren_luyen_toi_thieu": 60,
            "so_suat": 2,
            "loai": "Học bổng hỗ trợ sinh viên khó khăn",
            "yeu_cau": "Nộp minh chứng hoàn cảnh",
        })

        self.assertIsInstance(hb, HocBongVuotKho)
        self.assertTrue(hb.can_minh_chung)

        self.assertTrue(
            hb.kiem_tra_dieu_kien(3.0, 80, 7, "")[-1]
            .startswith("chưa cung cấp")
        )

        self.assertEqual(
            hb.kiem_tra_dieu_kien(3.0, 80, 7, "xac-nhan.pdf"),
            []
        )

    def test_nhap_trong_so_sai_tong_bi_tu_choi(self):
        hb = tao_hoc_bong(
            "HB02", "Học bổng học tập", 1_000_000, 2.0, 50,
            loai="Khuyến khích học tập",
            trong_so_gpa=60,
            trong_so_ren_luyen=25,
            trong_so_mon=10,
        )

        with self.assertRaisesRegex(ValueError, "bằng 100"):
            self.hb.them_hoc_bong(self.can_bo, hb)

    def test_nguong_dieu_kien_bien_duoc_tinh_la_dat(self):
        hb = HocBong(
            "HB03", "Học bổng ngưỡng", 1_000_000, 3.0, 50,
            diem_mon_toi_thieu=5
        )

        self.assertEqual(
            hb.kiem_tra_dieu_kien(3.0, 50, 5), []
        )

    def test_hoc_bong_bat_buoc_minh_chung_chan_nop_thieu(self):
        hb = tao_hoc_bong(
            "HB02", "Học bổng vượt khó", 2_000_000, 2.0, 50,
            loai="Hỗ trợ khó khăn",
            ngay_bat_dau="01/01/2026",
            ngay_ket_thuc="31/01/2026",
            can_minh_chung=True,
        )

        self.hb.them_hoc_bong(self.can_bo, hb)

        with self.assertRaisesRegex(ValueError, "minh chứng"):
            self.xet.nop_ho_so(
                self.can_bo, "2044240302", "HB02", 8,
                hom_nay=TRONG_HAN,
            )

    def test_can_bo_khong_the_tu_phe_duyet(self):
        hs = self.nop("2044240302", 8)

        self.xet.xep_hang(
            self.can_bo, "HB01", hom_nay=HET_HAN
        )

        with self.assertRaises(PermissionError):
            self.xet.phe_duyet(self.can_bo, hs.ma_ho_so)

    def test_tu_choi_de_xuat_day_ho_so_du_bi_len(self):
        an = self.nop("2044240301", 6)
        binh = self.nop("2044240302", 8)

        self.xet.xep_hang(
            self.can_bo, "HB01", hom_nay=HET_HAN
        )

        self.xet.tu_choi(
            self.hoi_dong,
            binh.ma_ho_so,
            "Thiếu minh chứng xác nhận."
        )

        self.assertEqual(binh.trang_thai, HS.TU_CHOI)
        self.assertEqual(an.trang_thai, HS.DE_XUAT)
        self.assertEqual(
            binh.ghi_chu, "Thiếu minh chứng xác nhận."
        )
        self.assertEqual(an.diem_xet, 82.5)

    def test_khong_xuat_csv_khi_chua_co_nguoi_trung_tuyen(self):
        duong_dan = os.path.join(self.temp.name, "trong.csv")

        with self.assertRaisesRegex(ValueError, "Chưa có hồ sơ"):
            xuat_danh_sach_trung_tuyen(
                self.can_bo,
                self.xet.danh_sach_ho_so,
                self.sv,
                self.hb,
                duong_dan,
                "HB01",
            )

    def test_chi_xuat_hoc_bong_da_duoc_phe_duyet(self):
        hs = self.nop("2044240302", 8)

        self.xet.xep_hang(
            self.can_bo, "HB01", hom_nay=HET_HAN
        )
        self.xet.phe_duyet(self.hoi_dong, hs.ma_ho_so)

        duong_dan = os.path.join(
            self.temp.name, "ket_qua.csv"
        )

        so_dong = xuat_danh_sach_trung_tuyen(
            self.can_bo,
            self.xet.danh_sach_ho_so,
            self.sv,
            self.hb,
            duong_dan,
            "HB01"
        )

        self.assertEqual(so_dong, 1)

        with open(
            duong_dan, encoding="utf-8-sig", newline=""
        ) as tep:
            rows = list(csv.reader(tep))

        self.assertEqual(rows[1][0], hs.ma_ho_so)
        self.assertEqual(rows[1][5], "89.50")

    # 8 TEST BỔ SUNG

    def test_khong_cho_phep_ma_sinh_vien_trong(self):
        with self.assertRaises(ValueError):
            self.xet.nop_ho_so(
                self.can_bo, "", "HB01", 8,
                "Đăng ký học bổng", hom_nay=TRONG_HAN
            )

    def test_khong_cho_phep_ma_hoc_bong_trong(self):
        with self.assertRaises(ValueError):
            self.xet.nop_ho_so(
                self.can_bo, "2044240301", "", 8,
                "Đăng ký học bổng", hom_nay=TRONG_HAN
            )

    def test_khong_cho_phep_ly_do_dang_ky_qua_1000_ky_tu(self):
        with self.assertRaises(ValueError):
            self.xet.nop_ho_so(
                self.can_bo, "2044240301", "HB01", 8,
                "A" * 1001, hom_nay=TRONG_HAN
            )

    def test_khong_cho_phep_minh_chung_qua_255_ky_tu(self):
        with self.assertRaises(ValueError):
            self.xet.nop_ho_so(
                self.can_bo, "2044240301", "HB01", 8,
                "Đăng ký học bổng",
                hom_nay=TRONG_HAN,
                minh_chung="A" * 256
            )

    def test_khong_cho_phep_tu_choi_khi_ly_do_trong(self):
        hs = self.nop("2044240302", 8)

        self.xet.xep_hang(
            self.can_bo, "HB01", hom_nay=HET_HAN
        )

        with self.assertRaises(ValueError):
            self.xet.tu_choi(
                self.hoi_dong, hs.ma_ho_so, ""
            )

    def test_khong_cho_phep_ly_do_tu_choi_qua_1000_ky_tu(self):
        hs = self.nop("2044240302", 8)

        self.xet.xep_hang(
            self.can_bo, "HB01", hom_nay=HET_HAN
        )

        with self.assertRaises(ValueError):
            self.xet.tu_choi(
                self.hoi_dong, hs.ma_ho_so, "A" * 1001
            )

    def test_tim_ho_so_khong_phan_biet_chu_hoa_chu_thuong(self):
        hs = self.nop("2044240302", 8)

        ket_qua = self.xet.tim_ho_so(
            hs.ma_ho_so.lower()
        )

        self.assertIsNotNone(ket_qua)
        self.assertEqual(ket_qua.ma_ho_so, hs.ma_ho_so)

    def test_tim_ho_so_co_khoang_trang_dau_cuoi(self):
        hs = self.nop("2044240302", 8)

        ket_qua = self.xet.tim_ho_so(
            "  " + hs.ma_ho_so + "  "
        )

        self.assertIsNotNone(ket_qua)
        self.assertEqual(ket_qua.ma_ho_so, hs.ma_ho_so)

    def test_quy_trinh_xep_hang_va_phe_duyet(self):
        # Tạo hồ sơ đăng ký
        hs = self.nop("2044240302", 8)

        # Ban đầu hồ sơ đang chờ xét
        self.assertEqual(hs.trang_thai, HS.CHO_XET)

        # Cán bộ CTSV thực hiện xếp hạng
        ket_qua = self.xet.xep_hang(
            self.can_bo,
            "HB01",
            hom_nay=HET_HAN
        )

        # Kiểm tra hồ sơ được chuyển sang Đề xuất
        self.assertIn(hs, ket_qua)
        self.assertEqual(hs.trang_thai, HS.DE_XUAT)

        # Hội đồng thực hiện phê duyệt
        self.xet.phe_duyet(
            self.hoi_dong,
            hs.ma_ho_so
        )

        # Kiểm tra trạng thái cuối cùng
        self.assertEqual(hs.trang_thai, HS.DA_DUYET)

if __name__ == "__main__":
    unittest.main()
