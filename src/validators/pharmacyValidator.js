const { body } = require('express-validator');

function medicineDate(field, label) {
  return body(field)
    .notEmpty()
    .withMessage(`${label} (${field}) không được để trống`)
    .bail()
    .isString()
    .withMessage(`${label} phải là chuỗi ngày (YYYY-MM-DD)`)
    .bail()
    .isDate({ format: 'YYYY-MM-DD', strictMode: true })
    .withMessage(`${label} phải là ngày hợp lệ (YYYY-MM-DD)`)
    .bail();
}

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

  medicineDate('NgaySanXuat', 'Ngày sản xuất'),

  medicineDate('HanSuDung', 'Hạn sử dụng')
    .if(medicineDate('NgaySanXuat', 'Ngày sản xuất'))
    .custom((hanSuDung, { req }) => hanSuDung > req.body.NgaySanXuat)
    .withMessage('Hạn sử dụng (HanSuDung) phải sau Ngày sản xuất (NgaySanXuat)'),
];

const customerPhoneValidationRules = [
  body('HoTenKhachHang')
    .isString()
    .withMessage('Tên khách hàng phải là chuỗi')
    .bail()
    .trim()
    .notEmpty()
    .withMessage('Tên khách hàng không được để trống'),

  body('SoDienThoai')
    .isString()
    .withMessage('Số điện thoại khách hàng phải là chuỗi')
    .bail()
    .trim()
    .notEmpty()
    .withMessage('Số điện thoại khách hàng không được để trống')
    .bail()
    .matches(/^0\d{9}$/)
    .withMessage('Số điện thoại khách hàng phải đủ 10 chữ số và bắt đầu bằng số 0'),
];

module.exports = {
  medicineValidationRules,
  customerPhoneValidationRules,
};
