// Danh mục 100 mẫu thuốc & sản phẩm nhà thuốc (tham khảo danh mục phổ biến tại FPT Long Châu)
const DRUGS_CATALOG = [
  // 1. GIẢM ĐAU - HẠ SỐT (TH001 - TH010)
  { maThuoc: "TH001", barcode: "8934588001", tenThuoc: "Panadol Extra Đỏ 500mg/65mg", hangSX: "GSK", nhom: "Giảm đau - Hạ sốt", keDon: false, donViLe: "Viên", giaLe: 1800, heSoVi: 12, heSoHop: 180, tonKho: 540, tonToiThieu: 100, soLo: "LC26-001", hsd: "2026-12-15" },
  { maThuoc: "TH002", barcode: "8934588002", tenThuoc: "Panadol Xanh 500mg Hạ Sốt", hangSX: "GSK", nhom: "Giảm đau - Hạ sốt", keDon: false, donViLe: "Viên", giaLe: 1300, heSoVi: 12, heSoHop: 120, tonKho: 480, tonToiThieu: 100, soLo: "LC26-002", hsd: "2027-08-20" },
  { maThuoc: "TH003", barcode: "8934588003", tenThuoc: "Hapacol 650mg Giảm Đau", hangSX: "DHG Pharma", nhom: "Giảm đau - Hạ sốt", keDon: false, donViLe: "Viên", giaLe: 1100, heSoVi: 10, heSoHop: 100, tonKho: 600, tonToiThieu: 100, soLo: "LC26-003", hsd: "2027-10-12" },
  { maThuoc: "TH004", barcode: "8934588004", tenThuoc: "Hapacol 250mg Gói Bột Sủi Cam (Trẻ Em)", hangSX: "DHG Pharma", nhom: "Giảm đau - Hạ sốt", keDon: false, donViLe: "Gói", giaLe: 2500, heSoVi: 0, heSoHop: 24, tonKho: 120, tonToiThieu: 40, soLo: "LC26-004", hsd: "2027-06-15" },
  { maThuoc: "TH005", barcode: "8934588005", tenThuoc: "Efferalgan 500mg Viên Sủi", hangSX: "UPSA Pháp", nhom: "Giảm đau - Hạ sốt", keDon: false, donViLe: "Viên", giaLe: 3500, heSoVi: 4, heSoHop: 16, tonKho: 160, tonToiThieu: 48, soLo: "LC26-005", hsd: "2026-12-22" },
  { maThuoc: "TH006", barcode: "8934588006", tenThuoc: "Tylenol 8 Hour 650mg", hangSX: "Janssen", nhom: "Giảm đau - Hạ sốt", keDon: false, donViLe: "Viên", giaLe: 2400, heSoVi: 10, heSoHop: 100, tonKho: 300, tonToiThieu: 50, soLo: "LC26-006", hsd: "2027-11-01" },
  { maThuoc: "TH007", barcode: "8934588007", tenThuoc: "Alaxan Giảm Đau Cơ Xương Khớp", hangSX: "United Pharma", nhom: "Giảm đau - Hạ sốt", keDon: false, donViLe: "Viên", giaLe: 1500, heSoVi: 10, heSoHop: 100, tonKho: 400, tonToiThieu: 80, soLo: "LC26-007", hsd: "2027-09-18" },
  { maThuoc: "TH008", barcode: "8934588008", tenThuoc: "Mobic 7.5mg Kháng Viêm Khớp", hangSX: "Boehringer Ingelheim", nhom: "Giảm đau - Hạ sốt", keDon: true, donViLe: "Viên", giaLe: 9500, heSoVi: 10, heSoHop: 20, tonKho: 100, tonToiThieu: 30, soLo: "LC26-008", hsd: "2028-01-10" },
  { maThuoc: "TH009", barcode: "8934588009", tenThuoc: "Celebrex 200mg Giảm Đau Khớp", hangSX: "Pfizer", nhom: "Giảm đau - Hạ sốt", keDon: true, donViLe: "Viên", giaLe: 14500, heSoVi: 10, heSoHop: 30, tonKho: 90, tonToiThieu: 30, soLo: "LC26-009", hsd: "2027-12-05" },
  { maThuoc: "TH010", barcode: "8934588010", tenThuoc: "Aspirin pH8 500mg", hangSX: "Mekophar", nhom: "Giảm đau - Hạ sốt", keDon: false, donViLe: "Viên", giaLe: 900, heSoVi: 10, heSoHop: 100, tonKho: 250, tonToiThieu: 60, soLo: "LC26-010", hsd: "2027-07-22" },

  // 2. KHÁNG SINH - KHÁNG VIÊM (TH011 - TH020)
  { maThuoc: "TH011", barcode: "8934588011", tenThuoc: "Augmentin 1g (875mg/125mg)", hangSX: "GSK", nhom: "Kháng sinh - Kháng viêm", keDon: true, donViLe: "Viên", giaLe: 18500, heSoVi: 7, heSoHop: 14, tonKho: 140, tonToiThieu: 42, soLo: "LC26-011", hsd: "2027-05-30" },
  { maThuoc: "TH012", barcode: "8934588012", tenThuoc: "Augmentin 625mg", hangSX: "GSK", nhom: "Kháng sinh - Kháng viêm", keDon: true, donViLe: "Viên", giaLe: 14000, heSoVi: 7, heSoHop: 14, tonKho: 112, tonToiThieu: 35, soLo: "LC26-012", hsd: "2027-06-25" },
  { maThuoc: "TH013", barcode: "8934588013", tenThuoc: "Klamentin 875/125mg", hangSX: "DHG Pharma", nhom: "Kháng sinh - Kháng viêm", keDon: true, donViLe: "Viên", giaLe: 6500, heSoVi: 7, heSoHop: 14, tonKho: 210, tonToiThieu: 50, soLo: "LC26-013", hsd: "2026-12-19" },
  { maThuoc: "TH014", barcode: "8934588014", tenThuoc: "Zinnat 500mg (Cefuroxim)", hangSX: "GSK", nhom: "Kháng sinh - Kháng viêm", keDon: true, donViLe: "Viên", giaLe: 21000, heSoVi: 10, heSoHop: 10, tonKho: 80, tonToiThieu: 30, soLo: "LC26-014", hsd: "2027-09-10" },
  { maThuoc: "TH015", barcode: "8934588015", tenThuoc: "Azithromycin 500mg Stella", hangSX: "Stella", nhom: "Kháng sinh - Kháng viêm", keDon: true, donViLe: "Viên", giaLe: 7000, heSoVi: 3, heSoHop: 3, tonKho: 90, tonToiThieu: 30, soLo: "LC26-015", hsd: "2027-11-15" },
  { maThuoc: "TH016", barcode: "8934588016", tenThuoc: "Amoxicillin 500mg Imexpharm", hangSX: "Imexpharm", nhom: "Kháng sinh - Kháng viêm", keDon: true, donViLe: "Viên", giaLe: 2000, heSoVi: 10, heSoHop: 100, tonKho: 350, tonToiThieu: 100, soLo: "LC26-016", hsd: "2027-08-05" },
  { maThuoc: "TH017", barcode: "8934588017", tenThuoc: "Cephalexin 500mg DHG", hangSX: "DHG Pharma", nhom: "Kháng sinh - Kháng viêm", keDon: true, donViLe: "Viên", giaLe: 2200, heSoVi: 10, heSoHop: 100, tonKho: 25, tonToiThieu: 80, soLo: "LC26-017", hsd: "2027-10-20" },
  { maThuoc: "TH018", barcode: "8934588018", tenThuoc: "Medrol 16mg (Methylprednisolon)", hangSX: "Pfizer", nhom: "Kháng sinh - Kháng viêm", keDon: true, donViLe: "Viên", giaLe: 4500, heSoVi: 10, heSoHop: 30, tonKho: 180, tonToiThieu: 50, soLo: "LC26-018", hsd: "2028-02-14" },
  { maThuoc: "TH019", barcode: "8934588019", tenThuoc: "Alpha Choay Kháng Viêm Giảm Phù Nề", hangSX: "Sanofi", nhom: "Kháng sinh - Kháng viêm", keDon: true, donViLe: "Viên", giaLe: 2500, heSoVi: 10, heSoHop: 30, tonKho: 300, tonToiThieu: 60, soLo: "LC26-019", hsd: "2027-07-08" },
  { maThuoc: "TH020", barcode: "8934588020", tenThuoc: "Clarithromycin 500mg Stella", hangSX: "Stella", nhom: "Kháng sinh - Kháng viêm", keDon: true, donViLe: "Viên", giaLe: 6000, heSoVi: 10, heSoHop: 20, tonKho: 120, tonToiThieu: 40, soLo: "LC26-020", hsd: "2027-12-30" },

  // 3. TIÊU HÓA - DẠ DÀY (TH021 - TH030)
  { maThuoc: "TH021", barcode: "8934588021", tenThuoc: "Gaviscon Dual Action Gói 10ml", hangSX: "Reckitt", nhom: "Tiêu hóa - Dạ dày", keDon: false, donViLe: "Gói", giaLe: 7500, heSoVi: 0, heSoHop: 24, tonKho: 144, tonToiThieu: 48, soLo: "LC26-021", hsd: "2027-09-12" },
  { maThuoc: "TH022", barcode: "8934588022", tenThuoc: "Phosphalugel Dạ Dày Chữ P", hangSX: "Sanofi", nhom: "Tiêu hóa - Dạ dày", keDon: false, donViLe: "Gói", giaLe: 4500, heSoVi: 0, heSoHop: 26, tonKho: 260, tonToiThieu: 52, soLo: "LC26-022", hsd: "2027-10-05" },
  { maThuoc: "TH023", barcode: "8934588023", tenThuoc: "Yumangel Dạ Dày Chữ Y Hàn Quốc", hangSX: "Yuhan", nhom: "Tiêu hóa - Dạ dày", keDon: false, donViLe: "Gói", giaLe: 5000, heSoVi: 0, heSoHop: 20, tonKho: 180, tonToiThieu: 40, soLo: "LC26-023", hsd: "2027-08-28" },
  { maThuoc: "TH024", barcode: "8934588024", tenThuoc: "Nexium Mups 40mg (Esomeprazol)", hangSX: "AstraZeneca", nhom: "Tiêu hóa - Dạ dày", keDon: true, donViLe: "Viên", giaLe: 26000, heSoVi: 7, heSoHop: 14, tonKho: 70, tonToiThieu: 28, soLo: "LC26-024", hsd: "2028-01-20" },
  { maThuoc: "TH025", barcode: "8934588025", tenThuoc: "Omeprazol 20mg Domesco", hangSX: "Domesco", nhom: "Tiêu hóa - Dạ dày", keDon: true, donViLe: "Viên", giaLe: 1500, heSoVi: 10, heSoHop: 100, tonKho: 300, tonToiThieu: 60, soLo: "LC26-025", hsd: "2027-05-11" },
  { maThuoc: "TH026", barcode: "8934588026", tenThuoc: "Smecta Vị Cam Trị Tiêu Chảy", hangSX: "Ipsen Pháp", nhom: "Tiêu hóa - Dạ dày", keDon: false, donViLe: "Gói", giaLe: 4200, heSoVi: 0, heSoHop: 30, tonKho: 210, tonToiThieu: 60, soLo: "LC26-026", hsd: "2026-12-26" },
  { maThuoc: "TH027", barcode: "8934588027", tenThuoc: "Enterogermina 2 Tỷ Bào Tử (Ống 5ml)", hangSX: "Sanofi", nhom: "Tiêu hóa - Dạ dày", keDon: false, donViLe: "Ống", giaLe: 8500, heSoVi: 10, heSoHop: 20, tonKho: 160, tonToiThieu: 40, soLo: "LC26-027", hsd: "2027-07-19" },
  { maThuoc: "TH028", barcode: "8934588028", tenThuoc: "Men Vi Sinh BioGaia Protectis 5ml", hangSX: "BioGaia Thụy Điển", nhom: "Tiêu hóa - Dạ dày", keDon: false, donViLe: "Chai", giaLe: 415000, heSoVi: 0, heSoHop: 1, tonKho: 12, tonToiThieu: 5, soLo: "LC26-028", hsd: "2027-11-11" },
  { maThuoc: "TH029", barcode: "8934588029", tenThuoc: "Berberin BM 100mg Traphaco", hangSX: "Traphaco", nhom: "Tiêu hóa - Dạ dày", keDon: false, donViLe: "Lọ", giaLe: 38000, heSoVi: 0, heSoHop: 1, tonKho: 8, tonToiThieu: 20, soLo: "LC26-029", hsd: "2027-09-09" },
  { maThuoc: "TH030", barcode: "8934588030", tenThuoc: "Oresol 245 Bù Nước Điện Giải Vị Cam", hangSX: "DHG Pharma", nhom: "Tiêu hóa - Dạ dày", keDon: false, donViLe: "Gói", giaLe: 2000, heSoVi: 0, heSoHop: 20, tonKho: 240, tonToiThieu: 60, soLo: "LC26-030", hsd: "2027-12-01" },

  // 4. HÔ HẤP - HO - CẢM CÚM (TH031 - TH040)
  { maThuoc: "TH031", barcode: "8934588031", tenThuoc: "Decolgen Forte Trị Cảm Cúm Nghẹt Mũi", hangSX: "United Pharma", nhom: "Hô hấp - Cảm cúm", keDon: false, donViLe: "Viên", giaLe: 1200, heSoVi: 4, heSoHop: 100, tonKho: 400, tonToiThieu: 80, soLo: "LC26-031", hsd: "2027-08-14" },
  { maThuoc: "TH032", barcode: "8934588032", tenThuoc: "Tiffy Dey Trị Sổ Mũi Cảm Cúm", hangSX: "Thai Nakorn Patana", nhom: "Hô hấp - Cảm cúm", keDon: false, donViLe: "Viên", giaLe: 1300, heSoVi: 4, heSoHop: 100, tonKho: 320, tonToiThieu: 80, soLo: "LC26-032", hsd: "2027-06-30" },
  { maThuoc: "TH033", barcode: "8934588033", tenThuoc: "Eugica Viên Nang Mềm Thảo Dược Trị Ho", hangSX: "Mega We Care", nhom: "Hô hấp - Cảm cúm", keDon: false, donViLe: "Viên", giaLe: 900, heSoVi: 10, heSoHop: 100, tonKho: 500, tonToiThieu: 100, soLo: "LC26-033", hsd: "2027-10-15" },
  { maThuoc: "TH034", barcode: "8934588034", tenThuoc: "Siro Ho Prospan Đức 100ml", hangSX: "Engelhard Đức", nhom: "Hô hấp - Cảm cúm", keDon: false, donViLe: "Chai", giaLe: 72000, heSoVi: 0, heSoHop: 1, tonKho: 35, tonToiThieu: 15, soLo: "LC26-034", hsd: "2027-09-25" },
  { maThuoc: "TH035", barcode: "8934588035", tenThuoc: "Siro Ho Bổ Phế Bảo Thanh 125ml", hangSX: "Hoa Linh", nhom: "Hô hấp - Cảm cúm", keDon: false, donViLe: "Chai", giaLe: 58000, heSoVi: 0, heSoHop: 1, tonKho: 40, tonToiThieu: 15, soLo: "LC26-035", hsd: "2027-11-20" },
  { maThuoc: "TH036", barcode: "8934588036", tenThuoc: "Viên Ngậm Strepsils Cool Mát Họng", hangSX: "Reckitt", nhom: "Hô hấp - Cảm cúm", keDon: false, donViLe: "Viên", giaLe: 2500, heSoVi: 8, heSoHop: 24, tonKho: 192, tonToiThieu: 48, soLo: "LC26-036", hsd: "2026-12-28" },
  { maThuoc: "TH037", barcode: "8934588037", tenThuoc: "Acemuc 200mg Gói Tiêu Đờm", hangSX: "Sanofi", nhom: "Hô hấp - Cảm cúm", keDon: false, donViLe: "Gói", giaLe: 2800, heSoVi: 0, heSoHop: 30, tonKho: 180, tonToiThieu: 60, soLo: "LC26-037", hsd: "2027-07-17" },
  { maThuoc: "TH038", barcode: "8934588038", tenThuoc: "Telfast HD 180mg Viêm Mũi Dị Ứng", hangSX: "Sanofi", nhom: "Hô hấp - Cảm cúm", keDon: false, donViLe: "Viên", giaLe: 7000, heSoVi: 10, heSoHop: 10, tonKho: 110, tonToiThieu: 30, soLo: "LC26-038", hsd: "2027-12-10" },
  { maThuoc: "TH039", barcode: "8934588039", tenThuoc: "Clarityne 10mg Chống Dị Ứng Mề Đay", hangSX: "Bayer", nhom: "Hô hấp - Cảm cúm", keDon: false, donViLe: "Viên", giaLe: 5500, heSoVi: 10, heSoHop: 10, tonKho: 90, tonToiThieu: 30, soLo: "LC26-039", hsd: "2027-08-08" },
  { maThuoc: "TH040", barcode: "8934588040", tenThuoc: "Xịt Mũi Otrivin 0.1% Giảm Nghẹt Mũi 10ml", hangSX: "GSK", nhom: "Hô hấp - Cảm cúm", keDon: false, donViLe: "Chai", giaLe: 56000, heSoVi: 0, heSoHop: 1, tonKho: 28, tonToiThieu: 10, soLo: "LC26-040", hsd: "2027-10-01" },

  // 5. TIM MẠCH - HUYẾT ÁP - MỠ MÁU (TH041 - TH050)
  { maThuoc: "TH041", barcode: "8934588041", tenThuoc: "Amlor 5mg (Amlodipin) Hạ Huyết Áp", hangSX: "Pfizer", nhom: "Tim mạch - Huyết áp", keDon: true, donViLe: "Viên", giaLe: 8500, heSoVi: 10, heSoHop: 30, tonKho: 150, tonToiThieu: 60, soLo: "LC26-041", hsd: "2028-01-15" },
  { maThuoc: "TH042", barcode: "8934588042", tenThuoc: "Coversyl 5mg (Perindopril)", hangSX: "Servier Pháp", nhom: "Tim mạch - Huyết áp", keDon: true, donViLe: "Viên", giaLe: 7500, heSoVi: 0, heSoHop: 30, tonKho: 120, tonToiThieu: 60, soLo: "LC26-042", hsd: "2027-11-30" },
  { maThuoc: "TH043", barcode: "8934588043", tenThuoc: "Coveram 5mg/5mg Kiểm Soát Huyết Áp", hangSX: "Servier Pháp", nhom: "Tim mạch - Huyết áp", keDon: true, donViLe: "Viên", giaLe: 12000, heSoVi: 0, heSoHop: 30, tonKho: 90, tonToiThieu: 30, soLo: "LC26-043", hsd: "2027-09-22" },
  { maThuoc: "TH044", barcode: "8934588044", tenThuoc: "Concor 5mg (Bisoprolol) Ổn Định Nhịp Tim", hangSX: "Merck Đức", nhom: "Tim mạch - Huyết áp", keDon: true, donViLe: "Viên", giaLe: 5200, heSoVi: 10, heSoHop: 30, tonKho: 180, tonToiThieu: 60, soLo: "LC26-044", hsd: "2027-12-18" },
  { maThuoc: "TH045", barcode: "8934588045", tenThuoc: "Micardis 40mg (Telmisartan)", hangSX: "Boehringer Ingelheim", nhom: "Tim mạch - Huyết áp", keDon: true, donViLe: "Viên", giaLe: 11500, heSoVi: 10, heSoHop: 30, tonKho: 90, tonToiThieu: 30, soLo: "LC26-045", hsd: "2027-08-19" },
  { maThuoc: "TH046", barcode: "8934588046", tenThuoc: "Losartan 50mg Stella", hangSX: "Stella", nhom: "Tim mạch - Huyết áp", keDon: true, donViLe: "Viên", giaLe: 2200, heSoVi: 10, heSoHop: 30, tonKho: 210, tonToiThieu: 60, soLo: "LC26-046", hsd: "2027-10-10" },
  { maThuoc: "TH047", barcode: "8934588047", tenThuoc: "Lipitor 20mg (Atorvastatin) Giảm Mỡ Máu", hangSX: "Pfizer", nhom: "Tim mạch - Huyết áp", keDon: true, donViLe: "Viên", giaLe: 17000, heSoVi: 10, heSoHop: 30, tonKho: 90, tonToiThieu: 30, soLo: "LC26-047", hsd: "2028-02-01" },
  { maThuoc: "TH048", barcode: "8934588048", tenThuoc: "Crestor 10mg (Rosuvastatin) Mỡ Máu", hangSX: "AstraZeneca", nhom: "Tim mạch - Huyết áp", keDon: true, donViLe: "Viên", giaLe: 19500, heSoVi: 14, heSoHop: 28, tonKho: 84, tonToiThieu: 28, soLo: "LC26-048", hsd: "2027-11-12" },
  { maThuoc: "TH049", barcode: "8934588049", tenThuoc: "Plavix 75mg (Clopidogrel) Chống Huyết Khối", hangSX: "Sanofi", nhom: "Tim mạch - Huyết áp", keDon: true, donViLe: "Viên", giaLe: 21500, heSoVi: 14, heSoHop: 14, tonKho: 14, tonToiThieu: 28, soLo: "LC26-049", hsd: "2027-07-04" },
  { maThuoc: "TH050", barcode: "8934588050", tenThuoc: "Vastarel MR 35mg Hỗ Trợ Thiếu Máu Cơ Tim", hangSX: "Servier Pháp", nhom: "Tim mạch - Huyết áp", keDon: true, donViLe: "Viên", giaLe: 4500, heSoVi: 30, heSoHop: 60, tonKho: 180, tonToiThieu: 60, soLo: "LC26-050", hsd: "2027-10-25" },

  // 6. TIỂU ĐƯỜNG - NỘI TIẾT (TH051 - TH060)
  { maThuoc: "TH051", barcode: "8934588051", tenThuoc: "Glucophage 500mg (Metformin)", hangSX: "Merck Pháp", nhom: "Tiểu đường - Nội tiết", keDon: true, donViLe: "Viên", giaLe: 2000, heSoVi: 10, heSoHop: 50, tonKho: 250, tonToiThieu: 50, soLo: "LC26-051", hsd: "2027-12-20" },
  { maThuoc: "TH052", barcode: "8934588052", tenThuoc: "Glucophage XR 1000mg Phóng Thích Kéo Dài", hangSX: "Merck Pháp", nhom: "Tiểu đường - Nội tiết", keDon: true, donViLe: "Viên", giaLe: 4800, heSoVi: 15, heSoHop: 30, tonKho: 150, tonToiThieu: 60, soLo: "LC26-052", hsd: "2027-09-14" },
  { maThuoc: "TH053", barcode: "8934588053", tenThuoc: "Diamicron MR 30mg Hạ Đường Huyết", hangSX: "Servier Pháp", nhom: "Tiểu đường - Nội tiết", keDon: true, donViLe: "Viên", giaLe: 3800, heSoVi: 30, heSoHop: 60, tonKho: 180, tonToiThieu: 60, soLo: "LC26-053", hsd: "2027-11-08" },
  { maThuoc: "TH054", barcode: "8934588054", tenThuoc: "Diamicron MR 60mg", hangSX: "Servier Pháp", nhom: "Tiểu đường - Nội tiết", keDon: true, donViLe: "Viên", giaLe: 7200, heSoVi: 15, heSoHop: 30, tonKho: 120, tonToiThieu: 30, soLo: "LC26-054", hsd: "2027-08-29" },
  { maThuoc: "TH055", barcode: "8934588055", tenThuoc: "Jardiance 25mg (Empagliflozin)", hangSX: "Boehringer Ingelheim", nhom: "Tiểu đường - Nội tiết", keDon: true, donViLe: "Viên", giaLe: 25000, heSoVi: 10, heSoHop: 30, tonKho: 60, tonToiThieu: 30, soLo: "LC26-055", hsd: "2028-03-01" },
  { maThuoc: "TH056", barcode: "8934588056", tenThuoc: "Forxiga 10mg (Dapagliflozin)", hangSX: "AstraZeneca", nhom: "Tiểu đường - Nội tiết", keDon: true, donViLe: "Viên", giaLe: 23500, heSoVi: 14, heSoHop: 28, tonKho: 56, tonToiThieu: 28, soLo: "LC26-056", hsd: "2027-10-30" },
  { maThuoc: "TH057", barcode: "8934588057", tenThuoc: "Janumet 50/1000mg Tiểu Đường Tuýp 2", hangSX: "MSD", nhom: "Tiểu đường - Nội tiết", keDon: true, donViLe: "Viên", giaLe: 16500, heSoVi: 14, heSoHop: 28, tonKho: 84, tonToiThieu: 28, soLo: "LC26-057", hsd: "2027-09-05" },
  { maThuoc: "TH058", barcode: "8934588058", tenThuoc: "Trajenta 5mg (Linagliptin)", hangSX: "Boehringer Ingelheim", nhom: "Tiểu đường - Nội tiết", keDon: true, donViLe: "Viên", giaLe: 20000, heSoVi: 10, heSoHop: 30, tonKho: 60, tonToiThieu: 30, soLo: "LC26-058", hsd: "2027-12-12" },
  { maThuoc: "TH059", barcode: "8934588059", tenThuoc: "Berlthyrox 50mcg Điều Trị Suy Giáp", hangSX: "Berlin-Chemie Đức", nhom: "Tiểu đường - Nội tiết", keDon: true, donViLe: "Viên", giaLe: 1500, heSoVi: 25, heSoHop: 50, tonKho: 150, tonToiThieu: 50, soLo: "LC26-059", hsd: "2027-07-28" },
  { maThuoc: "TH060", barcode: "8934588060", tenThuoc: "Levothyrox 50mcg Tuyến Giáp", hangSX: "Merck Pháp", nhom: "Tiểu đường - Nội tiết", keDon: true, donViLe: "Viên", giaLe: 1400, heSoVi: 25, heSoHop: 50, tonKho: 200, tonToiThieu: 50, soLo: "LC26-060", hsd: "2027-11-18" },

  // 7. VITAMIN & THỰC PHẨM CHỨC NĂNG (TH061 - TH070)
  { maThuoc: "TH061", barcode: "8934588061", tenThuoc: "Berocca Performance Hương Xoài (Tuýp 10 Viên)", hangSX: "Bayer", nhom: "Vitamin & TPCN", keDon: false, donViLe: "Tuýp", giaLe: 79000, heSoVi: 0, heSoHop: 1, tonKho: 45, tonToiThieu: 15, soLo: "LC26-061", hsd: "2026-12-20" },
  { maThuoc: "TH062", barcode: "8934588062", tenThuoc: "Pharmaton Essential Vitamin Tổng Hợp (30 Viên)", hangSX: "Sanofi", nhom: "Vitamin & TPCN", keDon: false, donViLe: "Hộp", giaLe: 215000, heSoVi: 0, heSoHop: 1, tonKho: 24, tonToiThieu: 10, soLo: "LC26-062", hsd: "2027-09-30" },
  { maThuoc: "TH063", barcode: "8934588063", tenThuoc: "Enervon C Tăng Sức Đề Kháng", hangSX: "United Pharma", nhom: "Vitamin & TPCN", keDon: false, donViLe: "Viên", giaLe: 3200, heSoVi: 10, heSoHop: 100, tonKho: 300, tonToiThieu: 60, soLo: "LC26-063", hsd: "2027-10-14" },
  { maThuoc: "TH064", barcode: "8934588064", tenThuoc: "DHC Vitamin C Bổ Sung Đề Kháng (Gói 60 Ngày)", hangSX: "DHC Nhật Bản", nhom: "Vitamin & TPCN", keDon: false, donViLe: "Gói", giaLe: 145000, heSoVi: 0, heSoHop: 1, tonKho: 38, tonToiThieu: 15, soLo: "LC26-064", hsd: "2028-04-01" },
  { maThuoc: "TH065", barcode: "8934588065", tenThuoc: "DHC Viên Uống Rau Củ Quả (Gói 60 Ngày)", hangSX: "DHC Nhật Bản", nhom: "Vitamin & TPCN", keDon: false, donViLe: "Gói", giaLe: 290000, heSoVi: 0, heSoHop: 1, tonKho: 22, tonToiThieu: 10, soLo: "LC26-065", hsd: "2028-03-15" },
  { maThuoc: "TH066", barcode: "8934588066", tenThuoc: "Blackmores Omega Double High Strength (90 Viên)", hangSX: "Blackmores Úc", nhom: "Vitamin & TPCN", keDon: false, donViLe: "Lọ", giaLe: 525000, heSoVi: 0, heSoHop: 1, tonKho: 18, tonToiThieu: 8, soLo: "LC26-066", hsd: "2027-12-22" },
  { maThuoc: "TH067", barcode: "8934588067", tenThuoc: "Blackmores Bio C 1000mg (Lọ 62 Viên)", hangSX: "Blackmores Úc", nhom: "Vitamin & TPCN", keDon: false, donViLe: "Lọ", giaLe: 365000, heSoVi: 0, heSoHop: 1, tonKho: 15, tonToiThieu: 6, soLo: "LC26-067", hsd: "2027-11-05" },
  { maThuoc: "TH068", barcode: "8934588068", tenThuoc: "Canxi Corbiere Extra 10ml Bổ Sung Canxi", hangSX: "Sanofi", nhom: "Vitamin & TPCN", keDon: false, donViLe: "Ống", giaLe: 6500, heSoVi: 10, heSoHop: 30, tonKho: 180, tonToiThieu: 60, soLo: "LC26-068", hsd: "2027-08-12" },
  { maThuoc: "TH069", barcode: "8934588069", tenThuoc: "Magne B6 Corbiere Giảm Căng Thẳng Mệt Mỏi", hangSX: "Sanofi", nhom: "Vitamin & TPCN", keDon: false, donViLe: "Viên", giaLe: 2200, heSoVi: 10, heSoHop: 50, tonKho: 250, tonToiThieu: 50, soLo: "LC26-069", hsd: "2027-09-01" },
  { maThuoc: "TH070", barcode: "8934588070", tenThuoc: "Elevit Bổ Bầu Chính Hãng (Hộp 30 Viên)", hangSX: "Bayer Úc", nhom: "Vitamin & TPCN", keDon: false, donViLe: "Hộp", giaLe: 420000, heSoVi: 0, heSoHop: 1, tonKho: 6, tonToiThieu: 10, soLo: "LC26-070", hsd: "2027-10-18" },

  // 8. BỔ NÃO - GAN - XƯƠNG KHỚP (TH071 - TH080)
  { maThuoc: "TH071", barcode: "8934588071", tenThuoc: "Hoạt Huyết Dưỡng Não Traphaco Bao Đường", hangSX: "Traphaco", nhom: "Bổ não - Gan - Khớp", keDon: false, donViLe: "Hộp", giaLe: 95000, heSoVi: 0, heSoHop: 1, tonKho: 55, tonToiThieu: 20, soLo: "LC26-071", hsd: "2027-11-25" },
  { maThuoc: "TH072", barcode: "8934588072", tenThuoc: "Tanakan 40mg Tăng Tuần Hoàn Não Pháp", hangSX: "Ipsen Pháp", nhom: "Bổ não - Gan - Khớp", keDon: false, donViLe: "Viên", giaLe: 4500, heSoVi: 15, heSoHop: 30, tonKho: 150, tonToiThieu: 45, soLo: "LC26-072", hsd: "2027-08-03" },
  { maThuoc: "TH073", barcode: "8934588073", tenThuoc: "Cebraton Viên Nang Mềm Bổ Não", hangSX: "Traphaco", nhom: "Bổ não - Gan - Khớp", keDon: false, donViLe: "Hộp", giaLe: 138000, heSoVi: 0, heSoHop: 1, tonKho: 32, tonToiThieu: 12, soLo: "LC26-073", hsd: "2027-09-17" },
  { maThuoc: "TH074", barcode: "8934588074", tenThuoc: "Boganic Forte Giải Độc Mát Gan (50 Viên)", hangSX: "Traphaco", nhom: "Bổ não - Gan - Khớp", keDon: false, donViLe: "Hộp", giaLe: 105000, heSoVi: 0, heSoHop: 1, tonKho: 48, tonToiThieu: 15, soLo: "LC26-074", hsd: "2027-12-08" },
  { maThuoc: "TH075", barcode: "8934588075", tenThuoc: "Legalon 140mg Bảo Vệ Tế Bào Gan", hangSX: "Madaus Đức", nhom: "Bổ não - Gan - Khớp", keDon: false, donViLe: "Viên", giaLe: 11000, heSoVi: 10, heSoHop: 30, tonKho: 90, tonToiThieu: 30, soLo: "LC26-075", hsd: "2027-10-22" },
  { maThuoc: "TH076", barcode: "8934588076", tenThuoc: "Jex Thế Hệ Mới Hỗ Trợ Xương Khớp (30 Viên)", hangSX: "Ecogreen Mỹ", nhom: "Bổ não - Gan - Khớp", keDon: false, donViLe: "Lọ", giaLe: 335000, heSoVi: 0, heSoHop: 1, tonKho: 20, tonToiThieu: 8, soLo: "LC26-076", hsd: "2028-01-12" },
  { maThuoc: "TH077", barcode: "8934588077", tenThuoc: "Blackmores Glucosamine 1500mg (180 Viên)", hangSX: "Blackmores Úc", nhom: "Bổ não - Gan - Khớp", keDon: false, donViLe: "Lọ", giaLe: 685000, heSoVi: 0, heSoHop: 1, tonKho: 14, tonToiThieu: 6, soLo: "LC26-077", hsd: "2028-02-20" },
  { maThuoc: "TH078", barcode: "8934588078", tenThuoc: "Cao Dán Giảm Đau Salonpas (Hộp 20 Miếng)", hangSX: "Hisamitsu Nhật", nhom: "Bổ não - Gan - Khớp", keDon: false, donViLe: "Gói", giaLe: 26000, heSoVi: 0, heSoHop: 1, tonKho: 65, tonToiThieu: 20, soLo: "LC26-078", hsd: "2027-11-30" },
  { maThuoc: "TH079", barcode: "8934588079", tenThuoc: "Gel Bôi Giảm Đau Khớp Voltaren Emulgel 20g", hangSX: "GSK", nhom: "Bổ não - Gan - Khớp", keDon: false, donViLe: "Tuýp", giaLe: 82000, heSoVi: 0, heSoHop: 1, tonKho: 25, tonToiThieu: 10, soLo: "LC26-079", hsd: "2026-12-24" },
  { maThuoc: "TH080", barcode: "8934588080", tenThuoc: "Dầu Gió Xanh Con Ó Singapore 24ml", hangSX: "Eagle Brand", nhom: "Bổ não - Gan - Khớp", keDon: false, donViLe: "Chai", giaLe: 125000, heSoVi: 0, heSoHop: 1, tonKho: 30, tonToiThieu: 10, soLo: "LC26-080", hsd: "2028-05-10" },

  // 9. MẮT - TAI MŨI HỌNG - DA LIỄU (TH081 - TH090)
  { maThuoc: "TH081", barcode: "8934588081", tenThuoc: "Thuốc Nhỏ Mắt V.Rohto Vitamin 13ml", hangSX: "Rohto Nhật", nhom: "Mắt - Da liễu", keDon: false, donViLe: "Chai", giaLe: 52000, heSoVi: 0, heSoHop: 1, tonKho: 60, tonToiThieu: 20, soLo: "LC26-081", hsd: "2027-09-15" },
  { maThuoc: "TH082", barcode: "8934588082", tenThuoc: "Nước Mắt Nhân Tạo Systane Ultra 15ml", hangSX: "Alcon Mỹ", nhom: "Mắt - Da liễu", keDon: false, donViLe: "Chai", giaLe: 118000, heSoVi: 0, heSoHop: 1, tonKho: 28, tonToiThieu: 10, soLo: "LC26-082", hsd: "2027-07-30" },
  { maThuoc: "TH083", barcode: "8934588083", tenThuoc: "Nước Mắt Nhân Tạo Refresh Tears 15ml", hangSX: "Allergan", nhom: "Mắt - Da liễu", keDon: false, donViLe: "Chai", giaLe: 75000, heSoVi: 0, heSoHop: 1, tonKho: 34, tonToiThieu: 12, soLo: "LC26-083", hsd: "2027-08-22" },
  { maThuoc: "TH084", barcode: "8934588084", tenThuoc: "Nước Muối Sinh Lý Fysoline Hồng (Hộp 40 Ống)", hangSX: "Gifrer Pháp", nhom: "Mắt - Da liễu", keDon: false, donViLe: "Ống", giaLe: 4000, heSoVi: 5, heSoHop: 40, tonKho: 200, tonToiThieu: 40, soLo: "LC26-084", hsd: "2027-10-10" },
  { maThuoc: "TH085", barcode: "8934588085", tenThuoc: "Xịt Mũi Nước Biển Sâu Xisat 75ml", hangSX: "Merap", nhom: "Mắt - Da liễu", keDon: false, donViLe: "Chai", giaLe: 44000, heSoVi: 0, heSoHop: 1, tonKho: 42, tonToiThieu: 15, soLo: "LC26-085", hsd: "2027-12-01" },
  { maThuoc: "TH086", barcode: "8934588086", tenThuoc: "Kem Bôi Nấm Da Nizoral Cream 2% 10g", hangSX: "Janssen", nhom: "Mắt - Da liễu", keDon: false, donViLe: "Tuýp", giaLe: 46000, heSoVi: 0, heSoHop: 1, tonKho: 26, tonToiThieu: 10, soLo: "LC26-086", hsd: "2027-06-18" },
  { maThuoc: "TH087", barcode: "8934588087", tenThuoc: "Gel Trị Mụn Klenzit MS 0.1% 15g", hangSX: "Glenmark", nhom: "Mắt - Da liễu", keDon: false, donViLe: "Tuýp", giaLe: 115000, heSoVi: 0, heSoHop: 1, tonKho: 19, tonToiThieu: 8, soLo: "LC26-087", hsd: "2027-11-04" },
  { maThuoc: "TH088", barcode: "8934588088", tenThuoc: "Gel Mờ Sẹo Dermatix Ultra 15g", hangSX: "Menarini Mỹ", nhom: "Mắt - Da liễu", keDon: false, donViLe: "Tuýp", giaLe: 310000, heSoVi: 0, heSoHop: 1, tonKho: 5, tonToiThieu: 10, soLo: "LC26-088", hsd: "2027-09-28" },
  { maThuoc: "TH089", barcode: "8934588089", tenThuoc: "Kem Dưỡng Phục Hồi La Roche-Posay B5 40ml", hangSX: "La Roche-Posay", nhom: "Mắt - Da liễu", keDon: false, donViLe: "Tuýp", giaLe: 355000, heSoVi: 0, heSoHop: 1, tonKho: 16, tonToiThieu: 6, soLo: "LC26-089", hsd: "2028-01-25" },
  { maThuoc: "TH090", barcode: "8934588090", tenThuoc: "Dung Dịch Sát Khuẩn Povidine 10% 90ml", hangSX: "Pharmedic", nhom: "Mắt - Da liễu", keDon: false, donViLe: "Chai", giaLe: 29000, heSoVi: 0, heSoHop: 1, tonKho: 50, tonToiThieu: 15, soLo: "LC26-090", hsd: "2027-08-11" },

  // 10. DỤNG CỤ Y TẾ & CHĂM SÓC CÁ NHÂN (TH091 - TH100)
  { maThuoc: "TH091", barcode: "8934588091", tenThuoc: "Nước Súc Miệng Listerine Cool Mint 250ml", hangSX: "Johnson & Johnson", nhom: "Dụng cụ y tế", keDon: false, donViLe: "Chai", giaLe: 76000, heSoVi: 0, heSoHop: 1, tonKho: 35, tonToiThieu: 10, soLo: "LC26-091", hsd: "2027-12-15" },
  { maThuoc: "TH092", barcode: "8934588092", tenThuoc: "Băng Cá Nhân Urgo Durable (Hộp 102 Miếng)", hangSX: "Urgo Pháp", nhom: "Dụng cụ y tế", keDon: false, donViLe: "Miếng", giaLe: 1000, heSoVi: 10, heSoHop: 102, tonKho: 306, tonToiThieu: 100, soLo: "LC26-092", hsd: "2028-06-01" },
  { maThuoc: "TH093", barcode: "8934588093", tenThuoc: "Khẩu Trang Y Tế 4 Lớp Famapro (Hộp 50 Cái)", hangSX: "Famapro", nhom: "Dụng cụ y tế", keDon: false, donViLe: "Hộp", giaLe: 35000, heSoVi: 0, heSoHop: 1, tonKho: 80, tonToiThieu: 25, soLo: "LC26-093", hsd: "2028-10-01" },
  { maThuoc: "TH094", barcode: "8934588094", tenThuoc: "Nhiệt Kế Điện Tử Đầu Cứng Omron MC-246", hangSX: "Omron Nhật", nhom: "Dụng cụ y tế", keDon: false, donViLe: "Cái", giaLe: 115000, heSoVi: 0, heSoHop: 1, tonKho: 18, tonToiThieu: 6, soLo: "LC26-094", hsd: "2029-12-31" },
  { maThuoc: "TH095", barcode: "8934588095", tenThuoc: "Máy Đo Huyết Áp Bắp Tay Omron HEM-8712", hangSX: "Omron Nhật", nhom: "Dụng cụ y tế", keDon: false, donViLe: "Bộ", giaLe: 950000, heSoVi: 0, heSoHop: 1, tonKho: 4, tonToiThieu: 5, soLo: "LC26-095", hsd: "2029-12-31" },
  { maThuoc: "TH096", barcode: "8934588096", tenThuoc: "Que Thử Đường Huyết Accu-Chek Instant (25 Que)", hangSX: "Roche Đức", nhom: "Dụng cụ y tế", keDon: false, donViLe: "Hộp", giaLe: 215000, heSoVi: 0, heSoHop: 1, tonKho: 15, tonToiThieu: 8, soLo: "LC26-096", hsd: "2026-12-17" },
  { maThuoc: "TH097", barcode: "8934588097", tenThuoc: "Cồn Y Tế 70 Độ Sát Trùng 500ml", hangSX: "Vĩnh Phúc", nhom: "Dụng cụ y tế", keDon: false, donViLe: "Chai", giaLe: 25000, heSoVi: 0, heSoHop: 1, tonKho: 45, tonToiThieu: 15, soLo: "LC26-097", hsd: "2028-03-20" },
  { maThuoc: "TH098", barcode: "8934588098", tenThuoc: "Bông Y Tế Bạch Tuyết Cắt Miếng 100g", hangSX: "Bạch Tuyết", nhom: "Dụng cụ y tế", keDon: false, donViLe: "Gói", giaLe: 22000, heSoVi: 0, heSoHop: 1, tonKho: 40, tonToiThieu: 15, soLo: "LC26-098", hsd: "2028-08-15" },
  { maThuoc: "TH099", barcode: "8934588099", tenThuoc: "Gạc Y Tế Vô Trùng Đông Fa 10x10cm (10 Miếng)", hangSX: "Đông Fa", nhom: "Dụng cụ y tế", keDon: false, donViLe: "Gói", giaLe: 12000, heSoVi: 0, heSoHop: 1, tonKho: 70, tonToiThieu: 20, soLo: "LC26-099", hsd: "2028-04-30" },
  { maThuoc: "TH100", barcode: "8934588100", tenThuoc: "Que Thử Thai Quickstick Chính Hãng", hangSX: "Pharmatech", nhom: "Dụng cụ y tế", keDon: false, donViLe: "Hộp", giaLe: 25000, heSoVi: 0, heSoHop: 1, tonKho: 55, tonToiThieu: 15, soLo: "LC26-100", hsd: "2027-11-10" }
];

// Danh sách khách hàng thân thiết mẫu (phục vụ kiểm thử tra cứu SĐT, cảnh báo dị ứng & lịch sử đơn)
const SAMPLE_CUSTOMERS = [
  {
    MaKH: 1,
    HoTen: "Phạm Minh Tuấn",
    SoDienThoai: "0905123456",
    DiaChi: "12 Lê Lợi, TP. Huế",
    NamSinh: 1985,
    GioiTinh: "Nam",
    GhiChuDiUng: "Dị ứng kháng sinh nhóm Penicillin (Augmentin, Amoxicillin)",
    NgayTao: "2026-11-15T08:30:00"
  },
  {
    MaKH: 2,
    HoTen: "Nguyễn Văn An",
    SoDienThoai: "0912345678",
    DiaChi: "45 Hùng Vương, TP. Huế",
    NamSinh: 1985,
    GioiTinh: "Nam",
    GhiChuDiUng: "Dị ứng nặng với Aspirin và nhóm Penicillin",
    NgayTao: "2026-11-20T09:15:00"
  },
  {
    MaKH: 3,
    HoTen: "Trần Thị Minh Châu",
    SoDienThoai: "0987654321",
    DiaChi: "88 Nguyễn Huệ, Đà Nẵng",
    NamSinh: 1968,
    GioiTinh: "Nữ",
    GhiChuDiUng: "Tiền sử cao huyết áp và tiểu đường tuýp 2 - tránh thuốc chứa corticoid",
    NgayTao: "2026-11-25T14:20:00"
  },
  {
    MaKH: 4,
    HoTen: "Hoàng Thị Lan",
    SoDienThoai: "0914987654",
    DiaChi: "09 Trần Phú, TP. Huế",
    NamSinh: 1992,
    GioiTinh: "Nữ",
    GhiChuDiUng: "",
    NgayTao: "2026-12-01T10:05:00"
  }
];

const SAMPLE_CUSTOMER_HISTORIES = {
  1: [
    {
      MaHD: 101,
      NgayLap: "2026-11-28T16:40:00",
      NguoiLap: "Trần Thị Dược Sĩ",
      ThongTinDonBacSi: null,
      TongTien: 36000,
      chiTietThuoc: [
        {
          MaLo: 3,
          SoLo: "LOT-PN-03",
          HanSuDung: "2027-11-30",
          MaThuoc: 1,
          TenThuoc: "Panadol Extra Đỏ 500mg/65mg",
          HoatChat: "Paracetamol 500mg + Caffeine 65mg",
          DonViBanLe: "Viên",
          LaThuocKeDon: false,
          SoLuongBan: 20,
          DonGiaBan: 1800,
          ThanhTien: 36000
        }
      ]
    },
    {
      MaHD: 92,
      NgayLap: "2026-11-18T09:10:00",
      NguoiLap: "Trần Thị Dược Sĩ",
      ThongTinDonBacSi: "BS. Nguyễn Quốc Bảo - Phòng khám Tai Mũi Họng",
      TongTien: 210000,
      chiTietThuoc: [
        {
          MaLo: 14,
          SoLo: "LC26-014",
          HanSuDung: "2027-09-10",
          MaThuoc: 14,
          TenThuoc: "Zinnat 500mg (Cefuroxim)",
          HoatChat: "Cefuroxime 500mg",
          DonViBanLe: "Viên",
          LaThuocKeDon: true,
          SoLuongBan: 10,
          DonGiaBan: 21000,
          ThanhTien: 210000
        }
      ]
    }
  ],
  2: [
    {
      MaHD: 105,
      NgayLap: "2026-11-30T11:25:00",
      NguoiLap: "Nguyễn Văn Quản Lý",
      ThongTinDonBacSi: null,
      TongTien: 70000,
      chiTietThuoc: [
        {
          MaLo: 5,
          SoLo: "LC26-005",
          HanSuDung: "2026-12-22",
          MaThuoc: 5,
          TenThuoc: "Efferalgan 500mg Viên Sủi",
          HoatChat: "Paracetamol 500mg",
          DonViBanLe: "Viên",
          LaThuocKeDon: false,
          SoLuongBan: 20,
          DonGiaBan: 3500,
          ThanhTien: 70000
        }
      ]
    }
  ],
  3: [
    {
      MaHD: 108,
      NgayLap: "2026-12-01T15:05:00",
      NguoiLap: "Trần Thị Dược Sĩ",
      ThongTinDonBacSi: "BS. Lê Minh - BV Trung ương Huế",
      TongTien: 252000,
      chiTietThuoc: [
        {
          MaLo: 4,
          SoLo: "LOT-AU-01",
          HanSuDung: "2027-10-03",
          MaThuoc: 2,
          TenThuoc: "Augmentin 625mg",
          HoatChat: "Amoxicillin + Acid Clavulanic",
          DonViBanLe: "Viên",
          LaThuocKeDon: true,
          SoLuongBan: 14,
          DonGiaBan: 18000,
          ThanhTien: 252000
        }
      ]
    }
  ]
};
