// Local demo server (not used on Vercel): serves the page and the /api routes.
// The API key stays on this machine; the browser only gets a short-lived wct_ token.
import { createServer } from "node:http";
import { readFileSync, existsSync } from "node:fs";
import { extname } from "node:path";

if (existsSync(".env.local")) {
  for (const line of readFileSync(".env.local", "utf8").split("\n")) {
    const m = line.match(/^\s*([A-Z0-9_]+)\s*=\s*"?([^"\r\n]*)"?\s*$/);
    if (m && m[2]) process.env[m[1]] = m[2].trim();
  }
}
const { registerCall, registerCanvasCall, createCanvasAgent, outbound, outcome, leads } = await import("./atoms.js");
const PORT = Number(process.env.PORT || 3000);
const TYPES = { ".html": "text/html; charset=utf-8", ".js": "text/javascript", ".svg": "image/svg+xml", ".png": "image/png", ".css": "text/css" };
const STATIC = new Set(["/index.html", "/canvas.html", "/usecases.js", "/smallest-logo.svg", "/smallest-mark.png"]);

function send(res, status, body) {
  res.writeHead(status, { "Content-Type": "application/json", "Cache-Control": "no-store" });
  res.end(JSON.stringify(body));
}
async function readBody(req) {
  let s = ""; for await (const c of req) s += c;
  try { return s ? JSON.parse(s) : {}; } catch { return {}; }
}

createServer(async (req, res) => {
  const url = new URL(req.url, "http://localhost");
  const p = url.pathname === "/" ? "/index.html" : url.pathname === "/canvas" ? "/canvas.html" : url.pathname;
  try {
    if (p === "/api/token" && req.method === "POST") { const b = await readBody(req); return send(res, 200, b.usecase === "canvas" ? await registerCanvasCall(b.agentId, b.sig) : await registerCall(b.usecase, b.variables)); }
    if (p === "/api/canvas" && req.method === "POST") { const b = await readBody(req); return send(res, 200, await createCanvasAgent(b)); }
    if (p === "/api/outbound" && req.method === "POST") { const b = await readBody(req); return send(res, 200, await outbound(b.usecase, b.phone, b.variables, req.headers["x-demo-pin"])); }
    if (p === "/api/outcome" && req.method === "GET") return send(res, 200, await outcome(url.searchParams.get("usecase"), url.searchParams.get("callId"), req.headers["x-demo-pin"], url.searchParams.get("sig")));
    if (p === "/api/leads" && req.method === "GET") return send(res, 200, await leads(req.headers["x-demo-pin"]));
    if (req.method === "GET" && STATIC.has(p)) {
      res.writeHead(200, { "Content-Type": TYPES[extname(p)] || "application/octet-stream" });
      return res.end(readFileSync("." + p));
    }
    res.writeHead(404); res.end("Not found");
  } catch (e) {
    send(res, e.status || 500, { error: e.message });
  }
}).listen(PORT, () => {
  const k = process.env.SMALLEST_API_KEY || "";
  console.log(`Goa workshop demo on http://localhost:${PORT} (key ${k ? k.slice(0, 3) + "… " + k.length + " chars" : "missing"})`);
});
