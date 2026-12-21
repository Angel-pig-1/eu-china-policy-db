/* Cloudflare Worker + D1 匿名访问统计后端（配合 analytics.html 使用） */
const ALLOWED_ORIGINS = new Set([
  'https://eu-policy.cn',
  'https://angel-pig-1.github.io',
  'http://127.0.0.1:8765',
]);

function corsHeaders(request) {
  const origin = request.headers.get('Origin') || '';
  const allow = ALLOWED_ORIGINS.has(origin) ? origin : 'https://eu-policy.cn';
  return {
    'Access-Control-Allow-Origin': allow,
    'Access-Control-Allow-Methods': 'GET, POST, OPTIONS',
    'Access-Control-Allow-Headers': 'Content-Type, Authorization',
    'Vary': 'Origin',
  };
}

function jsonResp(data, status, request) {
  return new Response(JSON.stringify(data), {
    status,
    headers: { 'Content-Type': 'application/json;charset=utf-8', ...corsHeaders(request) },
  });
}

function rowsToMap(results, keyField) {
  const map = {};
  for (const r of results || []) {
    if (r[keyField]) map[r[keyField]] = Number(r.cnt) || 0;
  }
  return map;
}

export default {
  async fetch(request, env) {
    if (request.method === 'OPTIONS') {
      return new Response(null, { status: 204, headers: corsHeaders(request) });
    }
    const url = new URL(request.url);

    if (url.pathname === '/collect' && request.method === 'POST') {
      let body;
      try { body = await request.json(); } catch { return jsonResp({ ok: false }, 400, request); }
      const allowedTypes = new Set(['pv', 'coll', 'search', 'pdf', 'export']);
      const type = String(body.type || '');
      if (!allowedTypes.has(type)) return jsonResp({ ok: false, error: 'invalid type' }, 400, request);

      const ts = Number.isFinite(body.ts) ? body.ts : Date.now();
      const day = /^\d{4}-\d{2}-\d{2}$/.test(String(body.day || '')) ? String(body.day) : new Date(ts).toISOString().slice(0, 10);
      const page = String(body.page || '').slice(0, 64);
      const coll = String(body.coll || '').slice(0, 8);
      const label = String(body.label || '').slice(0, 120);
      const device = body.device === 'mobile' ? 'mobile' : 'desktop';
      const sid = String(body.sid || '').slice(0, 48);

      await env.DB.prepare(
        'INSERT INTO events (ts, day, type, page, coll, label, device, sid) VALUES (?, ?, ?, ?, ?, ?, ?, ?)'
      ).bind(ts, day, type, page, coll, label, device, sid).run();
      return jsonResp({ ok: true }, 200, request);
    }

    if (url.pathname === '/stats' && request.method === 'GET') {
      if (env.ADMIN_TOKEN) {
        const auth = request.headers.get('Authorization') || '';
        if (auth !== `Bearer ${env.ADMIN_TOKEN}`) return jsonResp({ error: 'Unauthorized' }, 401, request);
      }
      const today = new Date().toISOString().slice(0, 10);
      const [totals, todayRow, trendRows, pagesRows, collsRows, queryRows, pdfRows, devRows, recentRows] = await Promise.all([
        env.DB.prepare(`SELECT
          SUM(CASE WHEN type='pv' THEN 1 ELSE 0 END) AS pv,
          COUNT(DISTINCT CASE WHEN type='pv' THEN sid ELSE NULL END) AS uv,
          SUM(CASE WHEN type='search' THEN 1 ELSE 0 END) AS searches,
          SUM(CASE WHEN type='pdf' THEN 1 ELSE 0 END) AS pdfOpens,
          SUM(CASE WHEN type='export' THEN 1 ELSE 0 END) AS exports
          FROM events`).first(),
        env.DB.prepare(`SELECT COUNT(*) AS cnt FROM events WHERE type='pv' AND day=?`).bind(today).first(),
        env.DB.prepare(`SELECT day, COUNT(*) AS cnt FROM events WHERE type='pv' GROUP BY day ORDER BY day DESC LIMIT 14`).all(),
        env.DB.prepare(`SELECT page, COUNT(*) AS cnt FROM events WHERE type='pv' GROUP BY page ORDER BY cnt DESC`).all(),
        env.DB.prepare(`SELECT coll, COUNT(*) AS cnt FROM events WHERE coll!='' AND type IN ('pv','coll') GROUP BY coll ORDER BY cnt DESC`).all(),
        env.DB.prepare(`SELECT label, COUNT(*) AS cnt FROM events WHERE type='search' AND label!='' GROUP BY label ORDER BY cnt DESC LIMIT 15`).all(),
        env.DB.prepare(`SELECT label, COUNT(*) AS cnt FROM events WHERE type='pdf' AND label!='' GROUP BY label ORDER BY cnt DESC LIMIT 12`).all(),
        env.DB.prepare(`SELECT device, COUNT(*) AS cnt FROM events WHERE type='pv' GROUP BY device`).all(),
        env.DB.prepare(`SELECT ts, day, type, page, coll, label, device FROM events ORDER BY ts DESC LIMIT 50`).all(),
      ]);

      return jsonResp({
        pv: Number(totals?.pv) || 0,
        uv: Number(totals?.uv) || 0,
        todayPv: Number(todayRow?.cnt) || 0,
        searches: Number(totals?.searches) || 0,
        pdfOpens: Number(totals?.pdfOpens) || 0,
        exports: Number(totals?.exports) || 0,
        trend: (trendRows?.results || []).reverse().map(r => ({ day: r.day, count: Number(r.cnt) || 0 })),
        pages: rowsToMap(pagesRows?.results, 'page'),
        colls: rowsToMap(collsRows?.results, 'coll'),
        queries: rowsToMap(queryRows?.results, 'label'),
        pdfs: rowsToMap(pdfRows?.results, 'label'),
        devices: rowsToMap(devRows?.results, 'device'),
        events: recentRows?.results || [],
      }, 200, request);
    }

    return jsonResp({ error: 'Not found' }, 404, request);
  },
};
