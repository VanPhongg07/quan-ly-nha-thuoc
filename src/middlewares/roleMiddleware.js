function authorizeRoles(...allowedRoles) {
  return (req, res, next) => {
    if (!req.user || !req.user.VaiTro) {
      return res.status(401).json({
        success: false,
        message: 'Chưa xác thực người dùng',
      });
    }

    if (!allowedRoles.includes(req.user.VaiTro)) {
      return res.status(403).json({
        success: false,
        message: `Vai trò "${req.user.VaiTro}" không có quyền truy cập chức năng này`,
      });
    }

    return next();
  };
}

module.exports = authorizeRoles;