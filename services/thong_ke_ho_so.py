"""Thống kê hồ sơ học bổng."""

from models.ho_so_hoc_bong import HoSoHocBong


class ThongKe:
    @staticmethod
    def tong_hop(danh_sach_ho_so):
        kq = {"tong_ho_so": len(danh_sach_ho_so)}
        for tt in HoSoHocBong.CAC_TRANG_THAI:
            kq[tt] = sum(h.trang_thai == tt for h in danh_sach_ho_so)
        kq["tong_tien"] = sum(h.gia_tri for h in danh_sach_ho_so
                              if h.trang_thai == HoSoHocBong.DA_DUYET)
        return kq

    @staticmethod
    def hien_thi(danh_sach_ho_so):
        kq = ThongKe.tong_hop(danh_sach_ho_so)
        print("\n===== THỐNG KÊ HỌC BỔNG =====")
        print(f"Tổng hồ sơ: {kq['tong_ho_so']}")
        for tt in HoSoHocBong.CAC_TRANG_THAI:
            print(f"{tt}: {kq[tt]}")
        print(f"Tổng kinh phí đã duyệt: {kq['tong_tien']:,.0f} VNĐ")
