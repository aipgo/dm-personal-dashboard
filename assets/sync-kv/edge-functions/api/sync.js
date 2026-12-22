/**
 * 双端同步 · EdgeOne Pages 边缘函数
 * 路由：/edge-functions/api/sync.js  →  https://你的域名/api/sync
 *
 * ── 部署前必须做的三件事（在腾讯云 EdgeOne Pages 控制台）──
 *   1. 「存储 - KV」页点「立即申请」开通 KV 账户
 *   2. 创建一个命名空间（namespace）
 *   3. 把命名空间绑定到本项目，**变量名填 DASH_KV**（下面的代码按这个名字取）
 * 不做这三步，函数会返回「KV 未绑定」。
 *
 * ── 安全模型 ──
 *   数据位置由「用户名」决定，身份由「密码」证明。两者分开，所以改密码不用搬数据。
 *   密码只在服务端比对 hash，前端代码里没有任何可以扒的凭据——这跟把环境 ID
 *   写进前端的做法有本质区别。
 *
 * ── 已知限制（都写在这儿，别让后来人重新踩）──
 *   · 请求体上限 1MB：数据里别放 base64 图片，图片类功能不参与同步
 *   · CPU 200ms：合并逻辑要保持简单，别在这里做重活
 *   · KV 最终一致性最长 60 秒：A 设备刚写完，B 设备可能读到旧值。
 *     所以前端必须本地优先 + 提供手动刷新，不能依赖回读
 */

const MAX_FAIL = 5;              // 连续失败几次后锁定
const LOCK_MS = 5 * 60 * 1000;   // 锁定时长
const MAX_BYTES = 700 * 1024;    // 留出余量，别贴着 1MB 上限

function json(obj, status = 200) {
  return new Response(JSON.stringify(obj), {
    status,
    headers: { 'content-type': 'application/json; charset=utf-8' }
  });
}

/** 绑定的命名空间可能注入为全局，也可能挂在 env 上，两种都兼容 */
function getKV(env) {
  if (typeof DASH_KV !== 'undefined') return DASH_KV;
  if (env && env.DASH_KV) return env.DASH_KV;
  return null;
}

/** KV 的 key 只允许数字字母下划线，所以一律 hash 成 hex */
async function hex(s) {
  const buf = await crypto.subtle.digest('SHA-256', new TextEncoder().encode(s));
  return Array.from(new Uint8Array(buf)).map(b => b.toString(16).padStart(2, '0')).join('');
}

function randSalt() {
  const a = new Uint8Array(16);
  crypto.getRandomValues(a);
  return Array.from(a).map(b => b.toString(16).padStart(2, '0')).join('');
}

/** 与前端 Store.mergeList 同一套规则：按 id 取修改时间更新的那条 */
function mergeList(a, b) {
  const m = new Map();
  for (const it of [...(a || []), ...(b || [])]) {
    if (!it || !it.id) continue;
    const prev = m.get(it.id);
    if (!prev || (it._u || 0) > (prev._u || 0)) m.set(it.id, it);
  }
  return Array.from(m.values());
}

/** 服务端合并，消除「两端同时 push」的竞态。数组逐条合并，单值保留已有 */
function mergeAll(server, client) {
  const out = Object.assign({}, server || {});
  for (const [k, cv] of Object.entries(client || {})) {
    if (k.startsWith('_')) continue;
    const sv = out[k];
    if (Array.isArray(cv)) out[k] = mergeList(Array.isArray(sv) ? sv : [], cv);
    else if (sv === undefined || sv === null) out[k] = cv;
  }
  return out;
}

export async function onRequestPost(context) {
  const { request, env } = context;
  const kv = getKV(env);
  if (!kv) {
    return json({ error: 'KV 未绑定。请在控制台创建命名空间并绑定到本项目，变量名填 DASH_KV' }, 500);
  }

  let body;
  try { body = await request.json(); }
  catch { return json({ error: '请求格式不对' }, 400); }

  const user = String(body.user || '').trim().toLowerCase();
  const pass = String(body.pass || '');
  const action = String(body.action || 'pull');

  if (user.length < 3 || user.length > 32) return json({ error: '用户名需要 3-32 个字符' }, 400);
  if (pass.length < 8) return json({ error: '密码至少 8 位' }, 400);

  const uid = await hex('u|' + user);
  const kAuth = 'auth_' + uid;
  const kData = 'data_' + uid;
  const kRate = 'rate_' + uid;

  // ── 限流：连续失败太多次就锁一段时间 ──
  const rate = (await kv.get(kRate, 'json')) || { n: 0, until: 0 };
  const now = Date.now();
  if (rate.until && now < rate.until) {
    const mins = Math.ceil((rate.until - now) / 60000);
    return json({ error: `密码错误次数过多，请 ${mins} 分钟后再试` }, 429);
  }

  const auth = await kv.get(kAuth, 'json');

  // ── 首次使用：把这个用户名注册下来 ──
  if (!auth) {
    if (action !== 'register' && action !== 'push') {
      return json({ error: 'NO_ACCOUNT' }, 404);
    }
    const salt = randSalt();
    const h = await hex(pass + '|' + salt);
    await kv.put(kAuth, JSON.stringify({ salt, hash: h, createdAt: now }));
    await kv.put(kData, JSON.stringify(body.data || {}));
    return json({ ok: true, created: true, data: body.data || {} });
  }

  // ── 验密码 ──
  const h = await hex(pass + '|' + auth.salt);
  if (h !== auth.hash) {
    const n = (rate.n || 0) + 1;
    await kv.put(kRate, JSON.stringify({
      n, until: n >= MAX_FAIL ? now + LOCK_MS : 0
    }));
    const left = MAX_FAIL - n;
    return json({ error: left > 0 ? `密码不对，还能试 ${left} 次` : '密码错误次数过多，已锁定 5 分钟' }, 401);
  }
  if (rate.n) await kv.put(kRate, JSON.stringify({ n: 0, until: 0 }));  // 验证通过就清零

  // ── 改密码：只换验证信息，数据一动不动 ──
  if (action === 'chpass') {
    const np = String(body.newPass || '');
    if (np.length < 8) return json({ error: '新密码至少 8 位' }, 400);
    const salt = randSalt();
    await kv.put(kAuth, JSON.stringify({
      salt, hash: await hex(np + '|' + salt), createdAt: auth.createdAt, changedAt: now
    }));
    return json({ ok: true, changed: true });
  }

  // ── 拉 ──
  if (action === 'pull') {
    return json({ ok: true, data: (await kv.get(kData, 'json')) || {} });
  }

  // ── 推：服务端合并后写回，并把合并结果返给客户端 ──
  if (action === 'push') {
    const raw = JSON.stringify(body.data || {});
    if (raw.length > MAX_BYTES) {
      return json({ error: '数据太大了（超过 700KB）。图片类内容不要参与同步' }, 413);
    }
    const server = (await kv.get(kData, 'json')) || {};
    const merged = mergeAll(server, body.data || {});
    await kv.put(kData, JSON.stringify(merged));
    return json({ ok: true, data: merged });
  }

  return json({ error: '未知操作' }, 400);
}

/** 浏览器预检 */
export function onRequestOptions() {
  return new Response(null, {
    status: 204,
    headers: { 'access-control-allow-methods': 'POST, OPTIONS', 'access-control-allow-headers': 'content-type' }
  });
}
