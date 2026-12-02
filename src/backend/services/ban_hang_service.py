from config.database import get_connection


def tao_hoa_don_fefo(ma_kh: int, ma_nd: int, chi_tiet_ban: list[dict]) -> int:
    if not chi_tiet_ban:
        raise ValueError("Hóa đơn phải có ít nhất một mặt hàng.")

    tong_tien = sum(item["soLuongMua"] * item["donGia"] for item in chi_tiet_ban)

    conn = get_connection()
    conn.autocommit = False
    cursor = conn.cursor()

    try:
        cursor.execute(
            """
            INSERT INTO HoaDon (MaKH, MaND, NgayLap, TongTien)
            OUTPUT INSERTED.MaHD
            VALUES (?, ?, GETDATE(), ?)
            """,
            (ma_kh, ma_nd, tong_tien),
        )
        ma_hd = int(cursor.fetchone()[0])

        for item in chi_tiet_ban:
            ma_thuoc = item["maThuoc"]
            so_luong_mua = item["soLuongMua"]
            he_so = item["heSoQuyDoi"]
            don_vi_ban = item["donViBan"]
            don_gia = item["donGia"]

            if so_luong_mua <= 0 or he_so < 1:
                raise ValueError(f"Số lượng hoặc hệ số quy đổi không hợp lệ (MaThuoc={ma_thuoc}).")

            can_tru = so_luong_mua * he_so

            cursor.execute(
                """
                SELECT MaLo, SoLuongTon
                FROM LoThuoc WITH (UPDLOCK, ROWLOCK)
                WHERE MaThuoc = ?
                  AND SoLuongTon > 0
                  AND HanSuDung > GETDATE()
                ORDER BY HanSuDung ASC
                """,
                (ma_thuoc,),
            )
            lo_kha_dung = cursor.fetchall()

            for ma_lo, ton_lo in lo_kha_dung:
                if can_tru == 0:
                    break

                lay_tu_lo = min(int(ton_lo), can_tru)

                cursor.execute(
                    """
                    UPDATE LoThuoc
                    SET SoLuongTon = SoLuongTon - ?
                    WHERE MaLo = ?
                    """,
                    (lay_tu_lo, ma_lo),
                )

                cursor.execute(
                    """
                    INSERT INTO ChiTietHoaDon (MaHD, MaLo, SoLuongBan, DonViBan, DonGia)
                    VALUES (?, ?, ?, ?, ?)
                    """,
                    (ma_hd, ma_lo, lay_tu_lo, don_vi_ban, don_gia),
                )

                can_tru -= lay_tu_lo

            if can_tru > 0:
                raise ValueError(
                    f"Không đủ tồn kho khả dụng cho thuốc mã {ma_thuoc} (còn thiếu {can_tru} đơn vị cơ sở)."
                )

        conn.commit()
        return ma_hd

    except Exception:
        conn.rollback()
        raise
    finally:
        cursor.close()
        conn.close()