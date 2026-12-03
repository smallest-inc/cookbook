// GET /api/leads -> latest rows from the Google Sheet lead log
import { leads } from "../atoms.js";
export default async function handler(req, res) {
  res.setHeader("Cache-Control", "no-store");
  try { res.status(200).json(await leads(req.headers["x-demo-pin"])); } catch (e) { res.status(e.status || 500).json({ error: e.message }); }
}
