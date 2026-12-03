// GET /api/outcome?usecase=…&callId=… -> post-call analytics
import { outcome } from "../atoms.js";
export default async function handler(req, res) {
  res.setHeader("Cache-Control", "no-store");
  try { res.status(200).json(await outcome(req.query?.usecase, req.query?.callId || null, req.headers["x-demo-pin"], req.query?.sig)); }
  catch (e) { res.status(e.status || 500).json({ error: e.message }); }
}
