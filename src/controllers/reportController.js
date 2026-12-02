function getProfitReport(req, res) {
  return res.status(200).json({
    success: true,
    message: 'Báo cáo lợi nhuận (chỉ dành cho Quản lý)',
    data: {
      doanhThu: 125000000,
      giaVon: 88000000,
      loiNhuan: 37000000,
    },
  });
}

module.exports = { getProfitReport };