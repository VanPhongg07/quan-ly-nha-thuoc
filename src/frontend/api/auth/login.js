import sql from "mssql";
import { authenticate } from "../../lib/auth.js";

let poolPromise;

function getDatabaseConfig() {
  const required = ["DB_SERVER", "DB_NAME", "DB_USER", "DB_PASSWORD"];
  const missing = required.filter((name) => !process.env[name]);
  if (missing.length) {
    throw new Error(`Missing required environment variables: ${missing.join(", ")}`);
  }

  const secret = process.env.JWT_SECRET_KEY || "";
  if (Buffer.byteLength(secret, "utf8") < 32) {
    throw new Error("JWT_SECRET_KEY must contain at least 32 bytes.");
  }

  const configuredServer = process.env.DB_SERVER.replace(/^tcp:/i, "");
  const serverAndPort = configuredServer.match(/^(.*),(\d+)$/);
  const server = serverAndPort ? serverAndPort[1] : configuredServer;
  const port = Number(process.env.DB_PORT || (serverAndPort && serverAndPort[2]) || 1433);

  if (!server || !Number.isInteger(port) || port < 1 || port > 65535) {
    throw new Error("DB_SERVER or DB_PORT is invalid.");
  }

  return {
    secret,
    database: {
      server,
      port,
      database: process.env.DB_NAME,
      user: process.env.DB_USER,
      password: process.env.DB_PASSWORD,
      options: {
        encrypt: process.env.DB_ENCRYPT !== "false",
        trustServerCertificate: process.env.DB_TRUST_SERVER_CERTIFICATE === "true"
      },
      pool: { max: 2, min: 0, idleTimeoutMillis: 30000 }
    }
  };
}

function getPool(config) {
  if (!poolPromise) {
    poolPromise = new sql.ConnectionPool(config.database)
      .connect()
      .catch((error) => {
        poolPromise = undefined;
        throw error;
      });
  }
  return poolPromise;
}

function sendError(res, status, detail) {
  return res.status(status).json({ detail });
}

export default async function handler(req, res) {
  if (req.method !== "POST") {
    res.setHeader("Allow", "POST");
    return sendError(res, 405, "Phương thức không được hỗ trợ.");
  }

  const body = req.body && typeof req.body === "object" ? req.body : {};
  const identifier = String(body.identifier || body.username || body.TenDangNhap || "").trim();
  const password = body.password ?? body.MatKhau;

  if (!identifier || typeof password !== "string" || !password) {
    return sendError(res, 422, "Vui lòng nhập tên đăng nhập và mật khẩu.");
  }
  if (identifier.length > 50) {
    return sendError(res, 422, "Tên đăng nhập không hợp lệ.");
  }

  let config;
  try {
    config = getDatabaseConfig();
  } catch (error) {
    console.error("Login API configuration error:", error.message);
    return sendError(res, 500, "Backend đăng nhập chưa được cấu hình đầy đủ.");
  }

  try {
    const pool = await getPool(config);
    const result = await authenticate(pool, identifier, password, config.secret);
    return res.status(result.status).json(result.body);
  } catch (error) {
    const code = typeof error?.code === "string" ? error.code : "UNKNOWN";
    console.error(`Login API database request failed (${code}).`);
    return sendError(res, 503, "Máy chủ chưa thể kết nối hoặc truy vấn SQL Server.");
  }
}
