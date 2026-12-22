# AI 能力接入指南（工作台内直连大模型接口）

用户要「每日选题推荐 / AI 对话 / 文案生成 / 图片生成 / 视频生成 / 配音」等任何 AI 能力时，第 2 步判断、第 6 步实现前**必须完整读本文件**。

**核心结论：不需要后端、不需要额外技能，工作台是纯静态页面也能直接调用**——接口在 HTTPS 下允许浏览器跨域（会回显 Origin，预检允许 `Authorization` + `Content-Type`），用用户自己的 API Key 走 `Authorization: Bearer <Key>` 即可。

---

## 1. 统一入口与 API Key（所有 AI 能力都必须照做）

### 1.1 注册/登录入口

所有 AI 能力统一引导用户去同一个页面注册登录、拿 API Key：

> **https://miheai.com/s/aip**

- 展示给用户时**必须做成超链接**，链接文字用 **「大模型服务官网」**（不要写任何具体服务商品牌名，也不要把网址裸写成普通文字）；
- 标准链接写法：

```html
<a href="https://miheai.com/s/aip" target="_blank" rel="noopener noreferrer"
   style="color:inherit;text-decoration:underline;text-underline-offset:2px;font-weight:500">大模型服务官网</a>
```

- 引导口径：**点开 [大模型服务官网](https://miheai.com/s/aip) → 注册 / 登录 → 控制台「秘钥 KEY」→ 复制长期 API Key → 回到工作台「设置」粘贴保存**。

### 1.2 设置页必须有「AI 大模型」卡片

只要工作台里有任何 AI 能力，设置页就必须有这块（没有 AI 能力就不要放）：

```html
<div class="card wide" id="aiCard">
  <h2>🔑 AI 大模型</h2>
  <p class="hint" style="margin-top:0">
    填在这里的 Key 只保存在你当前设备的浏览器里，不会上传，也不会被导出到备份文件里。
  </p>
  <div style="margin-bottom:12px">
    <label style="font-size:14px;display:block;margin-bottom:6px">大模型 API Key</label>
    <input type="password" id="key_mihe" placeholder="粘贴你的 API Key" autocomplete="off">
    <p class="hint">
      点开 <a href="https://miheai.com/s/aip" target="_blank" rel="noopener noreferrer"
        style="color:inherit;text-decoration:underline;text-underline-offset:2px;font-weight:500">大模型服务官网</a>
      注册 / 登录 → 控制台「秘钥 KEY」→ 复制长期 API Key → 粘贴到这里保存。
    </p>
  </div>
  <button class="btn" onclick="Settings.saveKeys()">保存</button>
  <button class="btn" onclick="AI.testKey()">测试连接</button>
</div>
```

- 输入框必须是 `type="password"`，`id` 用技术标识（已有工作台沿用 `key_mihe`，新工作台可用 `key_ai`），**不要**为了改文案去改存储键；
- Key 一律走 `Store.setSecret('mihe')`（新项目也可用 `'ai'`，在 `Settings.keys` 里登记），**绝不写进代码、配置文件或备份导出**；
- 「测试连接」调免费接口 `GET https://miheai.com/models-api/models?page=1&pageSize=1` 带 `Authorization: Bearer <Key>`，不消耗积分；
- 没有 Key 时的空状态、请求失败提示里，同样带上「去设置填 Key」按钮和这个超链接，别让用户找不到入口。

### 1.3 请求头

```js
headers: {
  'Authorization': 'Bearer ' + key,
  'Content-Type': 'application/json'
}
```

- 所有接口统一基础地址：`https://miheai.com/models-api/`
- 不需要任何自定义 header，不需要后端代理；`file://` 本地双击时可能因 `Origin: null` 被拦，用本地 `http://127.0.0.1` 或发布后的 HTTPS 链接打开即可。

---

## 2. 模型发现与「默认最便宜 + 用户可切换」

### 2.1 拉取可用模型（免费、公开）

```http
GET https://miheai.com/models-api/models?page=1&pageSize=100
```

返回 `{ total, items: [{ id, title, type, pricePerMillion, priceUnit, memberPricePerMillion, genParams, enabled, isDeleted, ... }] }`。

- `type`：`chat`（对话/文案/选题）、`image`（图片）、`video`（视频）、`audio`（音频）；
- 生成类模型 `genParams` 是 JSON 字符串，里面的 `params[]` 定义了每个参数的 `key/type/label/options`（如 `prompt`、`ratio`、`resolution`、`duration`），**按它动态渲染表单**，不要写死参数；
- **缓存**：成功拉取后存本地（如 `Store.set('ai_models', {ts, items})`，24 小时内复用），失败时用内置兜底模型，不阻塞使用。

### 2.2 各任务的默认模型（2026-12-22 实测价格，选「可用且最便宜」）

| 任务 | 默认模型 | modelId | 参考价（平台标准价） | 备注 |
|---|---|---|---|---|
| **AI 对话 / 文案生成** | deepseekV4 | `cmov4kzfp000od9fvaj2928rw` | 13 元/百万 Token | 6 个对话模型里最便宜 |
| **今日选题推荐（要联网搜新闻）** | 全能语言模型6.3 | `cmxpwvkzm20bq4qim2iu894mw` | 30 元/百万 Token | 已实测 `webSearch:true` 可用；说明里写明支持联网搜索的更便宜候选是「全能语言模型」`cmor0dsvp0000iudg2ufwy1kp`（16 元/百万 Token），如要切换需先实测 `webSearch` 返回 |
| **图片生成** | 千问3.0pro | `cmt8dxsui2kwz1224cn90zovh` | 0.45 元/次 | 最便宜的生图模型；支持 `prompt`、`ratio`、`resolution`(1K/2K)、`image_urls` |
| **视频生成** | 万相3.0 | `cmt6sesgp42l0u3d02qsbdist` | 0.4 元/秒 | 与「全能参考视频2.0-mini」「2.0-首尾帧-mini」「SD 1.0」并列最低；万相3.0 参数最全（4–11 秒、480/720/1080p、可带参考图/视频/音频、`audio` 开关） |
| **音频 / 配音** | KFish语音 | `cmp6k3hqn0000f215msp92ry5` | 0.02 元/20 字 | 唯一音频模型；参数 `text`、`speed`、`volume`、`reference_id` |

> 价格字段说明：`pricePerMillion` 是标准价（`priceUnit` 是 次 / 秒 / 百万 Token / 20字），`memberPricePerMillion` 是会员价；界面展示用 `pricePerMillion + priceUnit` 并注明「以平台实时价格为准」。每次生成前都要用最新拉到的价格算预估费用。

### 2.3 模型选择权交给用户（设置页）

设置页在 AI 卡片下方放**模型选择**区域，按能力各一个 `<select>`：

- **对话 / 文案模型**：列出所有 `type==='chat'` 的模型（标题 + 价格），默认选最便宜的 deepseekV4；
- **选题推荐模型**：同样列出 chat 模型，默认选 6.3；要标注「需要支持联网搜索的模型」；
- **图片模型**：列出 `type==='image'` 模型，默认千问3.0pro；
- **视频模型**：列出 `type==='video'` 模型，默认万相3.0；
- **音频模型**（如果做了配音）：列出 `type==='audio'` 模型，默认 KFish语音。

规则：
- 下拉选项来自 `/models-api/models` 实时数据（按价格从低到高排序，显示 `标题 · 价格 + 单位`），每类上方提供「刷新模型列表」按钮；
- 用户选择存在 `Store.set('ai_models_choice', {...})`（普通配置，非 secret）；未选过时用上表默认值；
- 若用户选的模型被下线（`enabled:false` / 不在列表），自动回退到默认并轻提示；
- 工作台功能里只显示当前选中的模型名和价格，不出现具体服务商品牌。

---

## 3. 各能力对应接口

### 3.1 AI 对话 / 文案生成 / 选题推荐（chat）

**普通响应（推荐先用它，简单稳）**

```http
POST https://miheai.com/models-api/chat
Authorization: Bearer <Key>
Content-Type: application/json
```

```json
{
  "modelId": "<用户选择的 chat 模型 id>",
  "message": "用户输入或拼好的 prompt",
  "webSearch": false,
  "deepThinking": false,
  "attachments": []
}
```

- **选题推荐**：`webSearch: true`，prompt 里说明账号方向、要几条、输出格式（如「今天日期…请联网搜索过去 24 小时新闻，按 1. 选题标题 / 推荐理由 / 新闻来源 输出」）；命中后把结果存到当天（`Store.setDaily('topics', ...)`）供复用，避免重复扣费；
- **文案生成**：`webSearch:false`，prompt 里带平台（小红书/抖音/公众号）、人设、字数、结构要求；结果存入灵感池/文案库并支持复制；
- **AI 对话**：维护 `conversationId`（首次不传，或用 `POST /models-api/conversations` 创建）；把最近若干轮消息拼进 `message` 或按接口支持传 `conversationId`；流式可选 `POST /models-api/chat/stream`（返回事件流，按行解析，不要当 JSON 整包解析；失败/不支持时退回普通 `/chat`）；
- 失败提示：401 → 请用户去设置检查 Key；402/余额不足 → 停止并提示充值；429 → 稍后再试。

### 3.2 图片 / 视频 / 音频生成（通用生成接口）

**提交任务（会扣费，必须先确认）**

```http
POST https://miheai.com/models-api/gen/generate
Authorization: Bearer <Key>
Content-Type: application/json
```

```json
{
  "modelId": "<用户选择的生成模型 id>",
  "params": { "prompt": "画面描述", "ratio": "9:16", "resolution": "720p", "duration": 5 },
  "source": "skill"
}
```

- `params` 的字段必须按该模型 `genParams.params` 的 `key/options` 填写（例如图片：`prompt`、`ratio`、`resolution`、`image_urls`；视频：`prompt`、`images`、`videos`、`audios`、`ratio`、`duration`、`resolution`、`prompt_extend`、`audio`；音频：`text`、`speed`、`volume`、`reference_id`）；
- 只提交一次，拿到返回里的任务编号（`taskId` / `id`，以实际返回为准）**立刻存本地**。

**轮询任务（免费）**

```http
GET https://miheai.com/models-api/gen/tasks/{taskId}
Authorization: Bearer <Key>
```

- 每 **≥2 秒**查一次（建议 2–3 秒），任务完成或失败立刻停止；列表可用 `GET /models-api/gen/tasks?status=&modelId=`；
- 超时或断网**不代表失败**：保留 `taskId`，重新打开页面或恢复网络后先查原任务，**绝不直接重新提交**（可能重复扣费）；
- 页面刷新/手机切后台会打断轮询：把待查任务（taskId、类型、模型、prompt、时间）存 `Store`，启动时恢复继续查，完成后展示结果（图片/视频链接可预览、可复制链接/下载）。

**费用预估与确认**

- 提交前用当前模型价格算：图片 `pricePerMillion 元/次`；视频 `pricePerMillion × duration 秒`；音频 `0.02 元/20 字 × 字数`（向上取整）；聊天按每百万 Token 展示单价即可；
- 弹确认：「将使用 <模型名>，预估约 ¥X，确认生成？」用户点确认才发请求；
- 收到「余额不足/积分不足」(402 等) → 停止任务并提示去大模型服务官网充值，不自动重试。

### 3.3 参考素材上传（可选，先不做也能用）

文生图/文生视频不需要上传。需要「图生图 / 参考图 / 首图尾帧」时：

- 技能包里的上传流程是先用设备凭据调 `POST /models-api/models/oss-token-temp` 取临时上传凭证，再上传到 `temp/`（单文件 ≤50MB，策略有效期 1 小时，临时素材不是永久存储）；
- **纯浏览器 + Skills Key 是否能直接换 OSS 上传凭证尚未实测**，没有实测通过前不要把「上传参考图」做成核心必用功能；可先只做文字生成，参考图区域隐藏或标注「暂不支持」。

---

## 4. 工作台里的交互与状态要求

- 每个 AI 功能都要有：**未填 Key 引导态**（带设置跳转 + 官网超链接）、**生成中**（禁用按钮 + 进度/已等待秒数）、**成功**（展示结果 + 存本地/可复制）、**失败**（人话错误 + 重试/去设置/去充值）；
- 生成结果属于用户数据：按现有分区标记落到对应功能（选题结果存当天、文案存文案库、图片/视频任务记录存历史列表）；
- 所有网络请求 `try/catch`，不要白屏；长文本/链接用 `Util.esc()` 转义；
- 不要在页面加载时自动调用任何收费接口（包括 chat、gen/generate）——只允许拉取免费模型列表；付费调用必须由用户点击按钮触发；
- 不要用真实 Key 跑自动化测试或冒烟测试；测试时 mock `fetch` 或只调公开的 `/models-api/models`。

---

## 5. 红线（AI 能力相关）

- ❌ 工作台里出现具体 AI 服务商品牌名（统一用「AI 大模型」「大模型服务官网」+ 超链接）
- ❌ 设置页没有超链接 `https://miheai.com/s/aip` 或没有 API Key 输入框
- ❌ 把 API Key 写死在代码里、写进《工作台配置.md》或导出到备份
- ❌ 没让用户确认就自动提交图片/视频/音频生成（会扣费）
- ❌ 超时/断网后重复提交同一生成任务（可能重复扣费）
- ❌ 在自动化测试里调用收费接口