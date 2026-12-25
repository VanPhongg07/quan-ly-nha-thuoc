const express = require('express');
const router = express.Router();
const authenticateJWT = require('../middlewares/authMiddleware');
const authorizeRoles = require('../middlewares/roleMiddleware');
const ROLES = require('../config/roles');
const { createImportSlip, createDisposalSlip } = require('../controllers/warehouseController');

router.post(
  '/imports',
  authenticateJWT,
  authorizeRoles(ROLES.THU_KHO),
  createImportSlip
);

router.post(
  '/disposals',
  authenticateJWT,
  authorizeRoles(ROLES.THU_KHO),
  createDisposalSlip
);

module.exports = router;