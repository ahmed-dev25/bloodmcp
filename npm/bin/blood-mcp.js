#!/usr/bin/env node
// Zero-install npx shim for bloodmcp.
//
//   npx -y blood-mcp filesystem --allow /path
//   npx -y blood-mcp fetch
//   npx -y blood-mcp install
//
// Downloads the prebuilt native binary for this OS/arch once into ~/.bloodmcp/bin
// (override with BLOODMCP_INSTALL_DIR), verifies its SHA-256 against SHA256SUMS.txt,
// then execs it with the remaining arguments. `fetch` maps to the separate
// bloodmcp-fetch binary. Set BLOODMCP_BASE_URL to use a mirror or a local release dir.
"use strict";
const fs = require("fs");
const os = require("os");
const path = require("path");
const crypto = require("crypto");
const http = require("http");
const https = require("https");
const { spawnSync } = require("child_process");

const VERSION = process.env.BLOODMCP_VERSION || "latest";
const BASE_URL = (process.env.BLOODMCP_BASE_URL ||
  (VERSION === "latest"
    ? "https://github.com/ahmed-dev25/bloodmcp/releases/latest/download"
    : `https://github.com/ahmed-dev25/bloodmcp/releases/download/v${VERSION}`)).replace(/\/+$/, "");
const INSTALL_DIR = process.env.BLOODMCP_INSTALL_DIR || path.join(os.homedir(), ".bloodmcp", "bin");

function platformKey() {
  const osName = process.platform === "win32" ? "windows" : process.platform === "darwin" ? "macos" : process.platform === "linux" ? "linux" : null;
  const arch = process.arch === "x64" ? "x86_64" : process.arch === "arm64" ? "arm64" : null;
  if (!osName || !arch) throw new Error(`bloodmcp: unsupported platform ${process.platform}/${process.arch}`);
  if (osName === "windows" && arch !== "x86_64") throw new Error("bloodmcp: Windows arm64 builds are not available yet");
  return { osName, arch };
}

function download(url, dest) {
  return new Promise((resolve, reject) => {
    const mod = url.startsWith("https:") ? https : http;
    const req = mod.get(url, { headers: { "User-Agent": "blood-mcp-npm" } }, (res) => {
      if (res.statusCode >= 300 && res.statusCode < 400 && res.headers.location) {
        res.resume();
        return download(new URL(res.headers.location, url).toString(), dest).then(resolve, reject);
      }
      if (res.statusCode !== 200) {
        res.resume();
        return reject(new Error(`bloodmcp: GET ${url} returned HTTP ${res.statusCode}`));
      }
      const out = fs.createWriteStream(dest);
      res.pipe(out);
      out.on("finish", () => out.close(() => resolve()));
      out.on("error", reject);
    });
    req.on("error", reject);
  });
}

function sha256(file) {
  return crypto.createHash("sha256").update(fs.readFileSync(file)).digest("hex");
}

async function ensureBinary() {
  const { osName, arch } = platformKey();
  const exe = osName === "windows" ? "bloodmcp.exe" : "bloodmcp";
  const fetchExe = osName === "windows" ? "bloodmcp-fetch.exe" : "bloodmcp-fetch";
  const binPath = path.join(INSTALL_DIR, exe);
  const fetchPath = path.join(INSTALL_DIR, fetchExe);
  const marker = path.join(INSTALL_DIR, ".source");
  const source = `${BASE_URL}|${osName}-${arch}`;
  if (fs.existsSync(binPath) && fs.existsSync(fetchPath) && fs.existsSync(marker) && fs.readFileSync(marker, "utf8") === source) {
    return { binPath, fetchPath };
  }
  const artifact = `bloodmcp-${osName}-${arch}.${osName === "windows" ? "zip" : "tar.gz"}`;
  const tmp = fs.mkdtempSync(path.join(os.tmpdir(), "bloodmcp-npm-"));
  try {
    const archive = path.join(tmp, artifact);
    const sums = path.join(tmp, "SHA256SUMS.txt");
    process.stderr.write(`blood-mcp: downloading ${artifact} from ${BASE_URL} ...\n`);
    await download(`${BASE_URL}/${artifact}`, archive);
    await download(`${BASE_URL}/SHA256SUMS.txt`, sums);
    const line = fs.readFileSync(sums, "utf8").split(/\r?\n/).find((l) => l.trim().endsWith(`  ${artifact}`));
    if (!line) throw new Error(`bloodmcp: ${artifact} not listed in SHA256SUMS.txt`);
    const expected = line.trim().split(/\s+/)[0].toLowerCase();
    const actual = sha256(archive);
    if (expected !== actual) throw new Error(`bloodmcp: checksum mismatch for ${artifact} (expected ${expected}, got ${actual})`);
    fs.mkdirSync(INSTALL_DIR, { recursive: true });
    const extractDir = path.join(tmp, "extract");
    fs.mkdirSync(extractDir);
    const r = osName === "windows"
      ? spawnSync("powershell", ["-NoProfile", "-Command", `Expand-Archive -LiteralPath '${archive}' -DestinationPath '${extractDir}' -Force`], { stdio: "inherit" })
      : spawnSync("tar", ["-xzf", archive, "-C", extractDir], { stdio: "inherit" });
    if (r.status !== 0) throw new Error("bloodmcp: failed to extract release archive");
    for (const f of [exe, fetchExe, "LICENSE", "NOTICE", "README.md"]) {
      const src = path.join(extractDir, f);
      if (fs.existsSync(src)) fs.copyFileSync(src, path.join(INSTALL_DIR, f));
    }
    if (osName !== "windows") {
      fs.chmodSync(binPath, 0o755);
      fs.chmodSync(fetchPath, 0o755);
    }
    fs.writeFileSync(marker, source);
    return { binPath, fetchPath };
  } finally {
    fs.rmSync(tmp, { recursive: true, force: true });
  }
}

async function main() {
  const args = process.argv.slice(2);
  const { binPath, fetchPath } = await ensureBinary();
  if (args[0] === "install") {
    console.log(`bloodmcp installed at ${binPath}`);
    console.log(`Add ${INSTALL_DIR} to your PATH, then run: bloodmcp doctor`);
    return 0;
  }
  let bin = binPath;
  let pass = args;
  if (args[0] === "fetch") {
    bin = fetchPath;
    pass = args.slice(1);
  }
  const r = spawnSync(bin, pass, { stdio: "inherit" });
  if (r.error) {
    console.error(`blood-mcp: ${r.error.message}`);
    return 1;
  }
  return r.status === null ? 1 : r.status;
}

main().then((code) => process.exit(code), (err) => {
  console.error(err && err.message ? err.message : String(err));
  process.exit(1);
});
