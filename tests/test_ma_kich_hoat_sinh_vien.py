"""Kiểm thử cấp và dùng mã kích hoạt tài khoản sinh viên."""

import json
import os
import shutil
import tempfile
import unittest
from unittest.mock import patch

from models.tai_khoan import SINH_VIEN, TaiKhoan
from services.quan_ly_sinh_vien import QuanLySinhVien
from services.quan_ly_tai_khoan import QuanLyTaiKhoan


class TestMaKichHoatSinhVien(unittest.TestCase):
    def setUp(self):
        self.thu_muc = tempfile.mkdtemp()
        self.ql_sv = QuanLySinhVien(
            os.path.join(self.thu_muc, "sinh_vien.json"), nhat_ky=False
        )
        self.ql_sv.them(
            "2044240001", "Nguyễn Văn An", "20DTH1", 3.2, 85
        )
        self.ql_sv.them(
            "2044240002", "Trần Thị Bình", "20DTH1", 3.5, 90
        )
        self.duong_dan_tai_khoan = os.path.join(self.thu_muc, "tai_khoan.json")
        self.ql_tk = QuanLyTaiKhoan(
            self.duong_dan_tai_khoan, ql_sv=self.ql_sv, nhat_ky=False
        )
        self.admin = self.ql_tk.khoi_tao_quan_tri("admin-pass-1")

    def tearDown(self):
        shutil.rmtree(self.thu_muc, ignore_errors=True)

    def test_cap_hang_loat_chi_luu_ban_bam_va_dung_ma_mot_lan(self):
        ds_ma = self.ql_tk.tao_ma_kich_hoat_hang_loat(self.admin)
        self.assertEqual(len(ds_ma), 2)
        self.assertEqual(len({d["ma_kich_hoat"] for d in ds_ma}), 2)

        duong_dan_ma = os.path.join(self.thu_muc, "ma_kich_hoat.json")
        with open(duong_dan_ma, encoding="utf-8") as tep:
            noi_dung_da_luu = tep.read()
        self.assertNotIn(ds_ma[0]["ma_kich_hoat"].replace("-", ""), noi_dung_da_luu)
        self.assertNotIn(ds_ma[1]["ma_kich_hoat"].replace("-", ""), noi_dung_da_luu)

        ql_tk_sau_khi_mo_lai = QuanLyTaiKhoan(
            self.duong_dan_tai_khoan, ql_sv=self.ql_sv, nhat_ky=False
        )
        ma = ds_ma[0]
        tai_khoan = ql_tk_sau_khi_mo_lai.kich_hoat_tai_khoan(
            ma["ma_sv"], ma["ma_kich_hoat"], "sv.2044240001", "sinhvien123"
        )
        self.assertEqual(tai_khoan.vai_tro, SINH_VIEN)
        self.assertEqual(tai_khoan.ma_sv, ma["ma_sv"])
        self.assertEqual(
            ql_tk_sau_khi_mo_lai.dang_nhap("sv.2044240001", "sinhvien123"),
            tai_khoan,
        )
        with self.assertRaisesRegex(ValueError, "không hợp lệ"):
            ql_tk_sau_khi_mo_lai.kich_hoat_tai_khoan(
                ma["ma_sv"], ma["ma_kich_hoat"], "sv.another", "sinhvien123"
            )

    def test_ma_sinh_vien_don_thuan_khong_du_de_dang_ky(self):
        with self.assertRaisesRegex(ValueError, "không hợp lệ"):
            self.ql_tk.kich_hoat_tai_khoan(
                "2044240001", "", "sv.2044240001", "sinhvien123"
            )

    def test_nhap_ma_bam_hien_huong_dan_va_khong_tieu_huy_ma_goc(self):
        ma = self.ql_tk.tao_ma_kich_hoat_hang_loat(self.admin)[0]
        with open(os.path.join(self.thu_muc, "ma_kich_hoat.json"), encoding="utf-8") as tep:
            ma_bam = next(
                d["ma_bam"] for d in json.load(tep) if d["ma_sv"] == ma["ma_sv"]
            )
        with self.assertRaisesRegex(ValueError, "đã nhập mã băm"):
            self.ql_tk.kich_hoat_tai_khoan(
                ma["ma_sv"], ma_bam, "sv.2044240001", "sinhvien123"
            )

        tk = self.ql_tk.kich_hoat_tai_khoan(
            ma["ma_sv"], ma["ma_kich_hoat"], "sv.2044240001", "sinhvien123"
        )
        self.assertEqual(tk.ma_sv, ma["ma_sv"])

    def test_ma_bi_rang_buoc_voi_dung_sinh_vien_va_cap_lai_vo_hieu_ma_cu(self):
        ds_ma = self.ql_tk.tao_ma_kich_hoat_hang_loat(self.admin)
        with self.assertRaisesRegex(ValueError, "không hợp lệ"):
            self.ql_tk.kich_hoat_tai_khoan(
                ds_ma[0]["ma_sv"], ds_ma[1]["ma_kich_hoat"],
                "sv.2044240001", "sinhvien123",
            )

        ma_moi = self.ql_tk.tao_ma_kich_hoat_hang_loat(self.admin)[0]
        with self.assertRaisesRegex(ValueError, "không hợp lệ"):
            self.ql_tk.kich_hoat_tai_khoan(
                ds_ma[0]["ma_sv"], ds_ma[0]["ma_kich_hoat"],
                "sv.2044240001", "sinhvien123",
            )
        tk = self.ql_tk.kich_hoat_tai_khoan(
            ma_moi["ma_sv"], ma_moi["ma_kich_hoat"],
            "sv.2044240001", "sinhvien123",
        )
        self.assertEqual(tk.ma_sv, ma_moi["ma_sv"])

    def test_ma_het_han_khong_the_dung(self):
        with patch("services.quan_ly_tai_khoan.time.time", return_value=1_000):
            ma = self.ql_tk.tao_ma_kich_hoat_hang_loat(self.admin)[0]
        with patch("services.quan_ly_tai_khoan.time.time", return_value=1_000 + 15 * 86400):
            with self.assertRaisesRegex(ValueError, "không hợp lệ"):
                self.ql_tk.kich_hoat_tai_khoan(
                    ma["ma_sv"], ma["ma_kich_hoat"],
                    "sv.2044240001", "sinhvien123",
                )

    def test_xuat_csv_co_du_thong_tin_phan_phoi_ma(self):
        ds_ma = self.ql_tk.tao_ma_kich_hoat_hang_loat(self.admin)
        duong_dan = os.path.join(self.thu_muc, "xuat", "ma.csv")
        self.ql_tk.xuat_ma_kich_hoat_csv(self.admin, ds_ma, duong_dan)
        with open(duong_dan, encoding="utf-8-sig") as tep:
            noi_dung = tep.read()
        self.assertIn("Mã sinh viên", noi_dung)
        self.assertIn(ds_ma[0]["ma_kich_hoat"], noi_dung)

    def test_danh_sach_trang_thai_co_ten_sinh_vien_va_khong_lo_ma_bam(self):
        ma = self.ql_tk.tao_ma_kich_hoat_hang_loat(self.admin)[0]
        dong = next(
            d for d in self.ql_tk.danh_sach_ma_kich_hoat(self.admin)
            if d["ma_sv"] == ma["ma_sv"]
        )
        self.assertEqual(dong["ho_ten"], "Nguyễn Văn An")
        self.assertEqual(dong["trang_thai"], "Chưa sử dụng")
        self.assertNotIn("ma_bam", dong)

        self.ql_tk.kich_hoat_tai_khoan(
            ma["ma_sv"], ma["ma_kich_hoat"], "sv.2044240001", "sinhvien123"
        )
        dong_sau_khi_dung = next(
            d for d in self.ql_tk.danh_sach_ma_kich_hoat(self.admin)
            if d["ma_sv"] == ma["ma_sv"]
        )
        self.assertEqual(dong_sau_khi_dung["trang_thai"], "Đã dùng")

    def test_sinh_vien_tu_doi_mat_khau_bang_mat_khau_hien_tai(self):
        ma = self.ql_tk.tao_ma_kich_hoat_hang_loat(self.admin)[0]
        tk = self.ql_tk.kich_hoat_tai_khoan(
            ma["ma_sv"], ma["ma_kich_hoat"], "sv.2044240001", "sinhvien123"
        )
        self.ql_tk.doi_mat_khau(tk, "sinhvien123", "matkhau-moi-123")
        self.assertEqual(
            self.ql_tk.dang_nhap("sv.2044240001", "matkhau-moi-123"),
            tk,
        )
        with self.assertRaisesRegex(ValueError, "Sai tên đăng nhập"):
            self.ql_tk.dang_nhap("sv.2044240001", "sinhvien123")

    def test_sinh_vien_chi_xem_duoc_diem_cua_chinh_minh(self):
        ma = self.ql_tk.tao_ma_kich_hoat_hang_loat(self.admin)[0]
        tk = self.ql_tk.kich_hoat_tai_khoan(
            ma["ma_sv"], ma["ma_kich_hoat"], "sv.2044240001", "sinhvien123"
        )
        self.ql_sv.tai_khoan = tk
        self.assertEqual(self.ql_sv.lay_theo_ma("2044240001").ho_ten, "Nguyễn Văn An")
        with self.assertRaises(PermissionError):
            self.ql_sv.lay_theo_ma("2044240002")

    def test_chi_quan_tri_duoc_cap_ma(self):
        sv = TaiKhoan.moi(
            "student", "Nguyễn Văn An", SINH_VIEN, "sinhvien123", "2044240001"
        )
        with self.assertRaises(PermissionError):
            self.ql_tk.tao_ma_kich_hoat_hang_loat(sv)
        with self.assertRaises(PermissionError):
            self.ql_tk.danh_sach_ma_kich_hoat(sv)


if __name__ == "__main__":
    unittest.main()
