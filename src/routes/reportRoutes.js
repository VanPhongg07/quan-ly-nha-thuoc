const express = require('express');
const router = express.Router();
const authenticateJWT = require('../middlewares/authMiddleware');
const authorizeRoles = require('../middlewares/roleMiddleware');
const ROLES = require('../config/roles');
const { getProfitReport } = require('../controllers/reportController');

router.get(
  '/profit',
  authenticateJWT,
  authorizeRoles(ROLES.QUAN_LY),
  getProfitReport
);

module.exports = router;