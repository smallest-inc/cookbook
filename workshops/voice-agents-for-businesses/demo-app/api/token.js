// POST /api/token {usecase, variables} -> single-use webcall token
import { registerCall, registerCanvasCall } from "../atoms.js";
export default async function handler(req, res) {
  res.setHeader("Cache-Control", "no-store");
  if (req.method !== "POST") { res.setHeader("Allow", "POST"); return res.status(405).json({ error: "Method not allowed" }); }
  try { const b = req.body || {}; res.status(200).json(b.usecase === "canvas" ? await registerCanvasCall(b.agentId, b.sig) : await registerCall(b.usecase, b.variables)); }
  catch (e) { res.status(e.status || 500).json({ error: e.message }); }
}
