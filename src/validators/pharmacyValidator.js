const { body } = require('express-validator');

const medicineValidationRules = [
  body('TenThuoc')
    .trim()
    .notEmpty()
    .withMessage('Tên thuốc không được để trống'),

  body('GiaBan')
    .notEmpty()
    .withMessage('Giá bán không được để trống')
    .isFloat({ gt: 0 })
    .withMessage('Giá bán (GiaBan) phải lớn hơn 0')
    .toFloat(),

  body('NgaySanXuat')
    .notEmpty()
    .withMessage('Ngày sản xuất (NgaySanXuat) không được để trống')
    .isISO8601()
    .withMessage('Ngày sản xuất phải đúng định dạng ngày (YYYY-MM-DD)'),

  body('HanSuDung')
    .notEmpty()
    .withMessage('Hạn sử dụng (HanSuDung) không được để trống')
    .isISO8601()
    .withMessage('Hạn sử dụng phải đúng định dạng ngày (YYYY-MM-DD)')
    .custom((hanSuDung, { req }) => {
      const nsx = new Date(req.body.NgaySanXuat);
      const hsd = new Date(hanSuDung);
      if (isNaN(nsx.getTime()) || isNaN(hsd.getTime())) {
        return true;
      }
      if (hsd <= nsx) {
        throw new Error('Hạn sử dụng (HanSuDung) phải sau Ngày sản xuất (NgaySanXuat)');
      }
      return true;
    }),
];

const customerPhoneValidationRules = [
  body('HoTenKhachHang')
    .trim()
    .notEmpty()
    .withMessage('Tên khách hàng không được để trống'),

  body('SoDienThoai')
    .trim()
    .notEmpty()
    .withMessage('Số điện thoại khách hàng không được để trống')
    .matches(/^0\d{9}$/)
    .withMessage('Số điện thoại khách hàng phải đủ 10 chữ số và bắt đầu bằng số 0'),
];

module.exports = {
  medicineValidationRules,
  customerPhoneValidationRules,
};