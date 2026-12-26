(function () {
  async function scanBarcodeFromVideo(videoEl, onDetected) {
    if (!("BarcodeDetector" in window)) {
      throw new Error("Trình duyệt không hỗ trợ BarcodeDetector. Hãy dùng máy quét USB hoặc nhập mã thủ công.");
    }
    const detector = new BarcodeDetector({ formats: ["ean_13", "ean_8", "code_128", "qr_code"] });
    const stream = await navigator.mediaDevices.getUserMedia({ video: { facingMode: "environment" } });
    videoEl.srcObject = stream;
    await videoEl.play();

    let active = true;
    const loop = async () => {
      if (!active) return;
      try {
        const codes = await detector.detect(videoEl);
        if (codes && codes.length > 0) {
          active = false;
          stream.getTracks().forEach((t) => t.stop());
          onDetected(codes[0].rawValue);
          return;
        }
      } catch {
        // Bỏ qua frame lỗi tạm thời
      }
      requestAnimationFrame(loop);
    };
    requestAnimationFrame(loop);

    return () => {
      active = false;
      stream.getTracks().forEach((t) => t.stop());
    };
  }

  async function printInvoice(maHoaDon) {
    const token =
      window.QLNT_AUTH && typeof window.QLNT_AUTH.getToken === "function"
        ? window.QLNT_AUTH.getToken()
        : localStorage.getItem("token") || localStorage.getItem("access_token") || "";
    const apiBase =
      (window.CONFIG && window.CONFIG.API_BASE_URL) || "http://127.0.0.1:8000/api";
    const headers = token ? { Authorization: `Bearer ${token}` } : {};

    let data = null;
    const primaryRes = await fetch(`${apiBase}/ban-hang/hoa-don/${encodeURIComponent(maHoaDon)}`, { headers });
    if (primaryRes.ok) {
      const hd = await primaryRes.json();
      data = {
        nha_thuoc: {
          ten: "QLNHATHUOC - Nhà thuốc chuẩn GPP",
          dia_chi: "Thuận Hóa, TP. Huế",
          hotline: "1800 6928",
        },
        hoa_don: {
          ma_hoa_don: hd.MaHD,
          ngay_lap: String(hd.NgayLap || "").replace("T", " ").slice(0, 16),
          nguoi_lap: hd.TenNguoiLap || "",
          khach_hang: hd.TenKhachHang || "Khách vãng lai",
          tong_tien: Number(hd.TongTien || 0),
          ghi_chu: hd.ThongTinDonBacSi || "",
        },
        items: (hd.chi_tiet || []).map((it) => ({
          ten_thuoc: it.TenThuoc,
          don_vi_tinh: it.DonViBanLe || "",
          so_lo: it.SoLo || "",
          han_su_dung: it.HanSuDung || "",
          so_luong: Number(it.SoLuongBan || 0),
          thanh_tien: Number(it.ThanhTien || 0),
        })),
      };
    } else {
      const fallbackRes = await fetch(`${apiBase}/mo-rong/hoa-don/${encodeURIComponent(maHoaDon)}/in`, { headers });
      if (!fallbackRes.ok) {
        throw new Error(`Không tải được hóa đơn ${maHoaDon} (HTTP ${fallbackRes.status})`);
      }
      data = await fallbackRes.json();
    }

    const rowsHtml = (data.items || [])
      .map(
        (it) => `
          <tr>
            <td>${it.ten_thuoc}<br><small>Lô: ${it.so_lo} | HSD: ${it.han_su_dung}</small></td>
            <td style="text-align:right;">${it.so_luong} ${it.don_vi_tinh}</td>
            <td style="text-align:right;">${Number(it.thanh_tien).toLocaleString("vi-VN")}đ</td>
          </tr>
        `
      )
      .join("");

    const win = window.open("", "_blank", "width=420,height=640");
    if (!win) return;
    win.document.write(`
      <!DOCTYPE html>
      <html lang="vi">
      <head>
        <meta charset="UTF-8" />
        <title>Hóa đơn ${data.hoa_don.ma_hoa_don}</title>
        <style>
          body { font-family: Arial, sans-serif; font-size: 13px; padding: 16px; color: #111; }
          h3 { margin: 0 0 4px; text-align: center; }
          .meta { text-align: center; font-size: 12px; color: #555; margin-bottom: 12px; }
          table { width: 100%; border-collapse: collapse; margin-top: 8px; }
          th, td { border-bottom: 1px dashed #ccc; padding: 6px 2px; vertical-align: top; }
          .total { margin-top: 12px; font-size: 15px; font-weight: 700; text-align: right; }
        </style>
      </head>
      <body>
        <h3>${data.nha_thuoc.ten}</h3>
        <div class="meta">${data.nha_thuoc.dia_chi} • Hotline: ${data.nha_thuoc.hotline}<br>Mã HĐ: <b>#${data.hoa_don.ma_hoa_don}</b> • ${data.hoa_don.ngay_lap || ""}${data.hoa_don.khach_hang ? `<br>Khách: ${data.hoa_don.khach_hang}` : ""}</div>
        <table>
          <thead><tr><th>Mặt hàng</th><th style="text-align:right;">SL</th><th style="text-align:right;">Thành tiền</th></tr></thead>
          <tbody>${rowsHtml}</tbody>
        </table>
        <div class="total">Tổng cộng: ${Number(data.hoa_don.tong_tien).toLocaleString("vi-VN")}đ</div>
        <script>window.onload = () => { window.print(); };</script>
      </body>
      </html>
    `);
    win.document.close();
  }

  window.QLNT_EXTRAS = {
    scanBarcodeFromVideo,
    printInvoice,
  };
})();