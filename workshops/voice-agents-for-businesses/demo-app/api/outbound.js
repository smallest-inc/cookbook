// POST /api/outbound {usecase, phone, variables} -> starts a real phone call
import { outbound } from "../atoms.js";
export default async function handler(req, res) {
  res.setHeader("Cache-Control", "no-store");
  if (req.method !== "POST") { res.setHeader("Allow", "POST"); return res.status(405).json({ error: "Method not allowed" }); }
  try { const b = req.body || {}; res.status(200).json(await outbound(b.usecase, b.phone, b.variables, req.headers["x-demo-pin"])); }
  catch (e) { res.status(e.status || 500).json({ error: e.message }); }
}
