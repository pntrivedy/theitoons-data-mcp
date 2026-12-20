#!/usr/bin/env node
// Thin launcher so npm users can run the Python stdio server.
// Requires python3 on PATH. Key comes from THEITOONS_API_KEY.
const { spawn } = require("child_process");
const path = require("path");
const server = path.join(__dirname, "..", "server.py");
const child = spawn("python3", [server, ...process.argv.slice(2)], { stdio: "inherit" });
child.on("exit", (code) => process.exit(code === null ? 1 : code));
