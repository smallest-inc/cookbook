// POST /api/canvas {code, business, call, ...} -> builds and publishes an agent from the agent canvas
import { createCanvasAgent } from "../atoms.js";
export default async function handler(req, res) {
  res.setHeader("Cache-Control", "no-store");
  if (req.method !== "POST") { res.setHeader("Allow", "POST"); return res.status(405).json({ error: "Method not allowed" }); }
  try { res.status(200).json(await createCanvasAgent(req.body || {})); }
  catch (e) { res.status(e.status || 500).json({ error: e.message }); }
}
