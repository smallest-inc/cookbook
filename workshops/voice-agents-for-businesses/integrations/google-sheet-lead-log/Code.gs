/**
 * Lead log for the Mhadei Cashew voice agent.
 *
 * The agent's `log_lead` tool POSTs JSON to this web app at the end of every call,
 * and each call becomes one row in the "Leads" sheet.
 *
 * Setup (about 3 minutes, no coding):
 *  1. Create a Google Sheet. Extensions > Apps Script. Paste this file. Save.
 *  2. Deploy > New deployment > type "Web app".
 *     Execute as: Me. Who has access: Anyone.
 *  3. Copy the web app URL (ends in /exec). Paste it as the tool URL in the agent
 *     (Tools > log_lead > URL), or export LEAD_WEBHOOK_URL=<url> before scripts/build_agents.py.
 *  4. Set SHARED_SECRET below to a long random string, and add ?key=<secret> to the URL everywhere
 *     you use it (the agent's tool URL, LEAD_WEBHOOK_URL, LEAD_SHEET_URL). Requests are refused until it is set.
 */
const SHEET_NAME = 'Leads';
const SHARED_SECRET = ''; // required: set a long random string, and add ?key=<it> to the URL everywhere you use it

const COLUMNS = [
  'received_at', 'lead_name', 'company', 'city', 'phone', 'enquiry_source',
  'products', 'quantity', 'buyer_type', 'delivery_city', 'timeline',
  'lead_temperature', 'next_step', 'email', 'notes', 'source'
];

function doPost(e) {
  if (!SHARED_SECRET || !e.parameter || e.parameter.key !== SHARED_SECRET) {
    return json_({ status: 'unauthorised' });
  }
  let body = {};
  try {
    body = JSON.parse(e.postData.contents || '{}');
  } catch (err) {
    return json_({ status: 'bad_json' });
  }
  const sheet = sheet_();
  const row = COLUMNS.map(c => c === 'received_at' ? new Date() : safe_(body[c]));
  sheet.appendRow(row);
  colour_(sheet, sheet.getLastRow(), String(body.lead_temperature || ''));
  return json_({ status: 'logged', row: sheet.getLastRow() });
}

// Lets the demo web app read the latest leads (GET .../exec?limit=10).
function doGet(e) {
  if (!SHARED_SECRET || !e.parameter || e.parameter.key !== SHARED_SECRET) {
    return json_({ status: 'unauthorised' });
  }
  const limit = Math.min(Math.max(1, Math.floor(Number(e.parameter && e.parameter.limit)) || 10), 50);
  const sheet = sheet_();
  const last = sheet.getLastRow();
  if (last < 2) return json_({ status: 'ok', leads: [] });
  const start = Math.max(2, last - limit + 1);
  const values = sheet.getRange(start, 1, last - start + 1, COLUMNS.length).getValues();
  const leads = values.reverse().map(r => Object.fromEntries(COLUMNS.map((c, i) => [c, r[i]])));
  return json_({ status: 'ok', leads });
}

// Text that starts with = + - or @ would run as a formula in Sheets, so store it as plain text.
function safe_(v) {
  if (v === undefined || v === null) return '';
  const s = String(v);
  return /^[=+\-@\t\r]/.test(s) ? "'" + s : s;
}

function sheet_() {
  const ss = SpreadsheetApp.getActiveSpreadsheet();
  let sheet = ss.getSheetByName(SHEET_NAME);
  if (!sheet) {
    sheet = ss.insertSheet(SHEET_NAME);
    sheet.appendRow(COLUMNS);
    sheet.setFrozenRows(1);
    sheet.getRange(1, 1, 1, COLUMNS.length).setFontWeight('bold');
  }
  return sheet;
}

function colour_(sheet, row, temp) {
  const colours = { hot: '#fde2e1', warm: '#fff4d6', cold: '#e8f0fe' };
  if (colours[temp]) sheet.getRange(row, 1, 1, COLUMNS.length).setBackground(colours[temp]);
}

function json_(obj) {
  return ContentService.createTextOutput(JSON.stringify(obj)).setMimeType(ContentService.MimeType.JSON);
}
