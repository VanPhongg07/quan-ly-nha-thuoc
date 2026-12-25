from config.database import db_session


def lay_danh_sach_ncc():
    with db_session() as conn:
        cursor = conn.cursor()
        cursor.execute(
            """
            SELECT MaNCC, TenNCC, SoDienThoai, DiaChi
            FROM NhaCungCap
            ORDER BY MaNCC DESC
            """
        )
        rows = cursor.fetchall()
        return [
            {
                "MaNCC": int(r[0]),
                "TenNCC": r[1],
                "SoDienThoai": r[2],
                "DiaChi": r[3],
            }
            for r in rows
        ]


def them_ncc(ten_ncc: str, so_dien_thoai: str | None, dia_chi: str | None):
    with db_session() as conn:
        cursor = conn.cursor()
        try:
            cursor.execute(
                """
                INSERT INTO NhaCungCap (TenNCC, SoDienThoai, DiaChi)
                OUTPUT INSERTED.MaNCC
                VALUES (?, ?, ?)
                """,
                (ten_ncc, so_dien_thoai, dia_chi),
            )
            ma_ncc = int(cursor.fetchone()[0])
            conn.commit()
            return {
                "MaNCC": ma_ncc,
                "TenNCC": ten_ncc,
                "SoDienThoai": so_dien_thoai,
                "DiaChi": dia_chi,
            }
        except Exception:
            conn.rollback()
            raise


def sua_ncc(ma_ncc: int, ten_ncc: str, so_dien_thoai: str | None, dia_chi: str | None):
    with db_session() as conn:
        cursor = conn.cursor()
        try:
            cursor.execute(
                """
                UPDATE NhaCungCap
                SET TenNCC = ?, SoDienThoai = ?, DiaChi = ?
                WHERE MaNCC = ?
                """,
                (ten_ncc, so_dien_thoai, dia_chi, ma_ncc),
            )
            updated = cursor.rowcount
            conn.commit()
            return updated > 0
        except Exception:
            conn.rollback()
            raise


def xoa_ncc(ma_ncc: int):
    with db_session() as conn:
        cursor = conn.cursor()
        try:
            cursor.execute("DELETE FROM NhaCungCap WHERE MaNCC = ?", (ma_ncc,))
            deleted = cursor.rowcount
            conn.commit()
            return deleted > 0
        except Exception:
            conn.rollback()
            raise
