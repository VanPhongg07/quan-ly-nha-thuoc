const { thuocTable } = require('../data/mockDb');

let lastMedicineId = thuocTable.reduce((max, item) => Math.max(max, item.MaThuoc), 0);

function createMedicine(req, res) {
  const newMed = {
    MaThuoc: ++lastMedicineId,
    TenThuoc: req.body.TenThuoc,
    GiaBan: req.body.GiaBan,
    NgaySanXuat: req.body.NgaySanXuat,
    HanSuDung: req.body.HanSuDung,
  };
  thuocTable.push(newMed);
  return res.status(201).json({
    success: true,
    message: 'Thêm thuốc thành công',
    data: newMed,
  });
}

function deleteMedicine(req, res) {
  const id = Number(req.params.id);
  const index = thuocTable.findIndex((m) => m.MaThuoc === id);
  if (index === -1) {
    return res.status(404).json({
      success: false,
      message: 'Không tìm thấy thuốc cần xóa',
    });
  }
  const [deleted] = thuocTable.splice(index, 1);
  return res.status(200).json({
    success: true,
    message: 'Xóa thuốc thành công',
    data: deleted,
  });
}

module.exports = { createMedicine, deleteMedicine };
