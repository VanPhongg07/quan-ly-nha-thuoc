const express = require('express');
const router = express.Router();
const authenticateJWT = require('../middlewares/authMiddleware');
const authorizeRoles = require('../middlewares/roleMiddleware');
const handleValidationErrors = require('../middlewares/validateMiddleware');
const { customerPhoneValidationRules } = require('../validators/pharmacyValidator');
const ROLES = require('../config/roles');
const { createSaleOrder, getCustomers } = require('../controllers/salesController');

router.post(
  '/orders',
  authenticateJWT,
  authorizeRoles(ROLES.DUOC_SI),
  customerPhoneValidationRules,
  handleValidationErrors,
  createSaleOrder
);

router.get(
  '/customers',
  authenticateJWT,
  authorizeRoles(ROLES.DUOC_SI),
  getCustomers
);

module.exports = router;