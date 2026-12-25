import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { after, before, test } from "node:test";
import bcrypt from "bcryptjs";
import jwt from "jsonwebtoken";
import sql from "mssql";
import { runInNewContext } from "node:vm";
import handler from "../api/auth/login.js";
import { authenticate } from "../lib/auth.js";

const environmentNames = [
  "DB_SERVER",
  "DB_NAME",
  "DB_USER",
  "DB_PASSWORD",
  "DB_PORT",
  "DB_ENCRYPT",
  "DB_TRUST_SERVER_CERTIFICATE",
  "JWT_SECRET_KEY"
];
const originalEnvironment = new Map(
  environmentNames.map((name) => [name, process.env[name]])
);

function invoke(method, body) {
  const response = {
    statusCode: 200,
    headers: {},
    status(statusCode) {
      this.statusCode = statusCode;
      return this;
    },
    setHeader(name, value) {
      this.headers[name] = value;
    },
    json(data) {
      this.body = data;
      return this;
    }
  };

  return handler({ method, body }, response).then(() => response);
}

before(() => {
  environmentNames.forEach((name) => delete process.env[name]);
});

after(() => {
  environmentNames.forEach((name) => {
    const value = originalEnvironment.get(name);
    if (value === undefined) {
      delete process.env[name];
    } else {
      process.env[name] = value;
    }
  });
});

test("rejects unsupported methods without contacting SQL Server", async () => {
  const response = await invoke("GET", {});

  assert.equal(response.statusCode, 405);
  assert.equal(response.headers.Allow, "POST");
});

test("rejects empty credentials without creating an access token", async () => {
  const response = await invoke("POST", { identifier: "", password: "" });

  assert.equal(response.statusCode, 422);
  assert.equal(response.body.access_token, undefined);
});

test("does not authenticate when production database settings are missing", async () => {
  const response = await invoke("POST", {
    identifier: "admin",
    password: "not-a-real-password"
  });

  assert.equal(response.statusCode, 500);
  assert.equal(response.body.access_token, undefined);
});

test("authenticates an active staff account and signs its role into the token", async () => {
  const secret = "test-only-secret-that-is-at-least-32-bytes";
  const passwordHash = await bcrypt.hash("correct-password", 4);
  const pool = {
    request() {
      return {
        input() {
          return this;
        },
        async query() {
          return {
            recordset: [{
              MaND: 7,
              TenDangNhap: "manager",
              MatKhauHash: passwordHash,
              HoTen: "Test Manager",
              VaiTro: "QuanLy",
              TrangThai: true
            }]
          };
        }
      };
    }
  };

  const result = await authenticate(pool, "manager", "correct-password", secret);
  const claims = jwt.verify(result.body.access_token, secret);

  assert.equal(result.status, 200);
  assert.equal(result.body.view_role, "admin");
  assert.equal(claims.sub_nd, 7);
  assert.equal(claims.role, "QuanLy");
});

test("rejects an incorrect staff password without issuing a token", async () => {
  const passwordHash = await bcrypt.hash("correct-password", 4);
  const pool = {
    request() {
      return {
        input() {
          return this;
        },
        async query() {
          return {
            recordset: [{
              MaND: 7,
              MatKhauHash: passwordHash,
              VaiTro: "QuanLy",
              TrangThai: true
            }]
          };
        }
      };
    }
  };

  const result = await authenticate(
    pool,
    "manager",
    "incorrect-password",
    "test-only-secret-that-is-at-least-32-bytes"
  );

  assert.equal(result.status, 401);
  assert.equal(result.body.access_token, undefined);
});

test("Vercel handler returns a verified login token when SQL Server returns an active user", async () => {
  const secret = "test-only-secret-that-is-at-least-32-bytes";
  const passwordHash = await bcrypt.hash("correct-password", 4);
  const originalConnectionPool = sql.ConnectionPool;
  Object.assign(process.env, {
    DB_SERVER: "test.database.example",
    DB_NAME: "PharmacyTest",
    DB_USER: "test-user",
    DB_PASSWORD: "test-password",
    JWT_SECRET_KEY: secret
  });
  sql.ConnectionPool = class {
    async connect() {
      return this;
    }

    request() {
      return {
        input() {
          return this;
        },
        async query() {
          return {
            recordset: [{
              MaND: 8,
              TenDangNhap: "staff",
              MatKhauHash: passwordHash,
              HoTen: "Test Staff",
              VaiTro: "DuocSi",
              TrangThai: true
            }]
          };
        }
      };
    }
  };

  try {
    const response = await invoke("POST", {
      identifier: "staff",
      password: "correct-password"
    });
    const claims = jwt.verify(response.body.access_token, secret);

    assert.equal(response.statusCode, 200);
    assert.equal(response.body.user.TenDangNhap, "staff");
    assert.equal(claims.sub_nd, 8);
    assert.equal(claims.role, "DuocSi");
  } finally {
    sql.ConnectionPool = originalConnectionPool;
    environmentNames.forEach((name) => delete process.env[name]);
  }
});

test("public frontend defaults its API base to the current Vercel origin", () => {
  const storage = new Map();
  const window = {
    location: {
      hostname: "quan-ly-nha-thuoc-frontend.vercel.app",
      origin: "https://quan-ly-nha-thuoc-frontend.vercel.app"
    }
  };
  const context = {
    window,
    localStorage: {
      getItem: (key) => storage.get(key) || null,
      setItem: (key, value) => storage.set(key, value),
      removeItem: (key) => storage.delete(key)
    }
  };
  const deploymentConfig = readFileSync(
    new URL("../js/deployment_config.js", import.meta.url),
    "utf8"
  );
  const appConfig = readFileSync(
    new URL("../js/config.js", import.meta.url),
    "utf8"
  );

  runInNewContext(deploymentConfig, context);
  runInNewContext(appConfig, context);

  assert.equal(
    window.CONFIG.API_BASE_URL,
    "https://quan-ly-nha-thuoc-frontend.vercel.app/api"
  );
});
