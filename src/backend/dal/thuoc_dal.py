from config.database import db_session


def lay_danh_sach_thuoc():
    with db_session() as conn:
        cursor = conn.cursor()
        cursor.execute(
            """
            SELECT MaThuoc, TenThuoc, DonViTinh, GiaBan, HoatChat
            FROM Thuoc
            ORDER BY MaThuoc DESC
            """
        )
        rows = cursor.fetchall()
        return [
            {
                "MaThuoc": int(r[0]),
                "TenThuoc": r[1],
                "DonViTinh": r[2],
                "GiaBan": float(r[3]),
                "HoatChat": r[4],
            }
            for r in rows
        ]


def them_thuoc(ten_thuoc: str, don_vi_tinh: str, gia_ban: float, hoat_chat: str | None):
    with db_session() as conn:
        cursor = conn.cursor()
        try:
            cursor.execute(
                """
                INSERT INTO Thuoc (TenThuoc, DonViTinh, GiaBan, HoatChat)
                OUTPUT INSERTED.MaThuoc
                VALUES (?, ?, ?, ?)
                """,
                (ten_thuoc, don_vi_tinh, gia_ban, hoat_chat),
            )
            ma_thuoc = int(cursor.fetchone()[0])
            conn.commit()
            return {
                "MaThuoc": ma_thuoc,
                "TenThuoc": ten_thuoc,
                "DonViTinh": don_vi_tinh,
                "GiaBan": float(gia_ban),
                "HoatChat": hoat_chat,
            }
        except Exception:
            conn.rollback()
            raise


def sua_thuoc(ma_thuoc: int, ten_thuoc: str, don_vi_tinh: str, gia_ban: float, hoat_chat: str | None):
    with db_session() as conn:
        cursor = conn.cursor()
        try:
            cursor.execute(
                """
                UPDATE Thuoc
                SET TenThuoc = ?, DonViTinh = ?, GiaBan = ?, HoatChat = ?
                WHERE MaThuoc = ?
                """,
                (ten_thuoc, don_vi_tinh, gia_ban, hoat_chat, ma_thuoc),
            )
            updated = cursor.rowcount
            conn.commit()
            return updated > 0
        except Exception:
            conn.rollback()
            raise


def xoa_thuoc(ma_thuoc: int):
    with db_session() as conn:
        cursor = conn.cursor()
        try:
            cursor.execute("DELETE FROM Thuoc WHERE MaThuoc = ?", (ma_thuoc,))
            deleted = cursor.rowcount
            conn.commit()
            return deleted > 0
        except Exception:
            conn.rollback()
            raise
