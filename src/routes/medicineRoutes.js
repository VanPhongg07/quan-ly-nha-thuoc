const express = require('express');
const router = express.Router();
const authenticateJWT = require('../middlewares/authMiddleware');
const authorizeRoles = require('../middlewares/roleMiddleware');
const handleValidationErrors = require('../middlewares/validateMiddleware');
const { medicineValidationRules } = require('../validators/pharmacyValidator');
const ROLES = require('../config/roles');
const { createMedicine, deleteMedicine } = require('../controllers/medicineController');

router.post(
  '/',
  authenticateJWT,
  authorizeRoles(ROLES.QUAN_LY, ROLES.THU_KHO),
  medicineValidationRules,
  handleValidationErrors,
  createMedicine
);

router.delete(
  '/:id',
  authenticateJWT,
  authorizeRoles(ROLES.QUAN_LY),
  deleteMedicine
);

module.exports = router;