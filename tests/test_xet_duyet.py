import os
import tempfile
import unittest
from datetime import date

from models.hoc_bong import HocBong
from models.ho_so_hoc_bong import HoSoHocBong as HS
from services.quan_ly_hoc_bong import QuanLyHocBong
from services.quan_ly_sinh_vien import QuanLySinhVien
from services.thong_ke_ho_so import ThongKe
from services.xet_duyet import XetDuyetHocBong

TRONG_HAN = date(2026, 1, 15)
HET_HAN = date(2026, 3, 1)
A, B, C = "2000000001", "2000000002", "2000000003"


class TestXetDuyet(unittest.TestCase):
    def setUp(self):
        thu_muc = tempfile.TemporaryDirectory()
        self.addCleanup(thu_muc.cleanup)
        duong_dan = lambda ten: os.path.join(thu_muc.name, ten)
        self.sv = QuanLySinhVien(duong_dan("sv.json"), nhat_ky=False)
        for ma, ten, gpa in ((A, "Nguyễn Văn An", 3.9), (B, "Trần Thị Bình", 3.5),
                             (C, "Lê Văn Cường", 2.0)):
            self.sv.them(ma, ten, "DHKL16A", gpa, 85)
        self.hb = QuanLyHocBong(duong_dan("hb.json"))
        self.hb.them_hoc_bong(HocBong("HB1", "Khuyến khích", 1000, 3.0, 80,
                                      ngay_bat_dau="01/01/2026", ngay_ket_thuc="31/01/2026"))
        self.duong_dan_hs = duong_dan("hs.json")
        self.xet = XetDuyetHocBong(self.sv, self.hb, self.duong_dan_hs)

    def nop(self, ma, ngay=TRONG_HAN, diem_mon=7):
        return self.xet.nop_ho_so(ma, "HB1", diem_mon, "canbo", hom_nay=ngay)

    def xep(self):
        return self.xet.xep_hang("HB1", "canbo", hom_nay=HET_HAN)

    def test_chan_nop_trung_va_ngoai_han(self):
        self.nop(A)
        with self.assertRaises(ValueError):
            self.nop(A)
        with self.assertRaises(ValueError):
            self.nop(B, ngay=HET_HAN)

    def test_khong_xep_hang_khi_con_han(self):
        with self.assertRaises(ValueError):
            self.xet.xep_hang("HB1", "canbo", hom_nay=TRONG_HAN)

    def test_xep_hang_theo_so_suat(self):
        a, b, c = self.nop(A), self.nop(B), self.nop(C)
        self.xep()
        self.assertEqual((a.trang_thai, b.trang_thai, c.trang_thai),
                         (HS.DE_XUAT, HS.DU_BI, HS.KHONG_DAT))

    def test_diem_mon_thap_bi_loai(self):
        a = self.nop(A, diem_mon=4)
        self.xep()
        self.assertEqual(a.trang_thai, HS.KHONG_DAT)

    def test_nguoi_de_xuat_khong_tu_duyet(self):
        a = self.nop(A)
        self.xep()
        with self.assertRaises(ValueError):
            self.xet.phe_duyet(a.ma_ho_so, "canbo")
        self.xet.phe_duyet(a.ma_ho_so, "truongphong")
        self.assertEqual(a.trang_thai, HS.DA_DUYET)
        with self.assertRaises(ValueError):
            self.xet.tu_choi(a.ma_ho_so, "truongphong", "đổi ý")

    def test_tu_choi_don_du_bi_va_luu_file(self):
        a, b = self.nop(A), self.nop(B)
        self.xep()
        with self.assertRaises(ValueError):
            self.xet.tu_choi(a.ma_ho_so, "truongphong", " ")
        self.xet.tu_choi(a.ma_ho_so, "truongphong", "Thiếu minh chứng")
        self.assertEqual(b.trang_thai, HS.DE_XUAT)
        self.xet.phe_duyet(b.ma_ho_so, "truongphong")
        doc_lai = XetDuyetHocBong(self.sv, self.hb, self.duong_dan_hs)
        self.assertEqual(ThongKe.tong_hop(doc_lai.danh_sach_ho_so)["tong_tien"], 1000)


if __name__ == "__main__":
    unittest.main()
