(function () {
  async function scanBarcodeFromVideo(videoEl, onDetected) {
    if (!("BarcodeDetector" in window)) {
      throw new Error("TrĂ¬nh duyá»‡t khĂ´ng há»— trá»£ BarcodeDetector. HĂ£y dĂ¹ng mĂ¡y quĂ©t USB hoáº·c nháº­p mĂ£ thá»§ cĂ´ng.");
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
        // Bá» qua frame lá»—i táº¡m thá»i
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
        : localStorage.getItem("access_token") || localStorage.getItem("token") || "";
    const apiBase =
      (window.CONFIG && window.CONFIG.API_BASE_URL) || ((window.location.hostname === "localhost" || window.location.hostname === "127.0.0.1") ? "http://127.0.0.1:8000/api" : "");

    const res = await fetch(`${apiBase}/mo-rong/hoa-don/${encodeURIComponent(maHoaDon)}/in`, {
      headers: token ? { Authorization: `Bearer ${token}` } : {},
    });
    if (!res.ok) {
      throw new Error(`KhĂ´ng táº£i Ä‘Æ°á»£c hĂ³a Ä‘Æ¡n ${maHoaDon} (HTTP ${res.status})`);
    }
    const data = await res.json();
    const rowsHtml = (data.items || [])
      .map(
        (it) => `
          <tr>
            <td>${it.ten_thuoc}<br><small>LĂ´: ${it.so_lo} | HSD: ${it.han_su_dung}</small></td>
            <td style="text-align:right;">${it.so_luong} ${it.don_vi_tinh}</td>
            <td style="text-align:right;">${Number(it.thanh_tien).toLocaleString("vi-VN")}Ä‘</td>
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
        <title>HĂ³a Ä‘Æ¡n ${data.hoa_don.ma_hoa_don}</title>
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
        <div class="meta">${data.nha_thuoc.dia_chi} â€¢ Hotline: ${data.nha_thuoc.hotline}<br>MĂ£ HÄ: <b>${data.hoa_don.ma_hoa_don}</b></div>
        <table>
          <thead><tr><th>Máº·t hĂ ng</th><th style="text-align:right;">SL</th><th style="text-align:right;">ThĂ nh tiá»n</th></tr></thead>
          <tbody>${rowsHtml}</tbody>
        </table>
        <div class="total">Tá»•ng cá»™ng: ${Number(data.hoa_don.tong_tien).toLocaleString("vi-VN")}Ä‘</div>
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