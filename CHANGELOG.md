# 更新日志

## v1.5.3 · 2026-12-27

**按 WorkBuddy 技能审计两条 P1 提示整改**
- `SKILL.md` 的 `description` 精简到 450 字符（≤500），保留触发短语、三特征判据、排除场景和宿主识别说明
- 花生壳发布 CLI 改为技能目录内局部安装（`npm install --no-save --no-package-lock --no-audit --no-fund @aweray/hsk-cli`），后续命令统一走本地路径 `"<skill>/node_modules/.bin/hsk-cli"`（文档简写 `"<hsk>"`），不再全局安装、不改动 `package.json` / lock 文件
- `README.md`、发布指南与测试提示词同步说明

## v1.5.2 · 2026-12-27

**按全新安装逐分支实测并修正文档/校验脚本**
- `validate_dashboard.py`：同步卡片检测改为匹配真实 `id="syncCard"` DOM 元素，不再被单设备残留的 `Settings.renderSync` 字符串误报
- `SKILL.md` / `build-guide.md`：单设备删除清单补齐 `Settings` 的 `enableSync / changePass / renderSync` 与 `this.renderSync()`；JS 插入锚点改为实际存在的 `App.init();`（原 `/* ==== 功能：设置 START ==== */` 在骨架中不存在）
- WorkBuddy 分支：删除过时的 `kind=web` 与 `node.url` 字段，改为回执里的 `url` / `page.url`；`onUpdated` 自查改为按 `databaseIds` 过滤；AI Key 按 `workbuddy-html` 规范处理，不写进源码/在线表/公开页/聊天，官方不支持安全存储就如实说明
- 修正 `iterate-guide.md` 的 `workbench-html` 笔误、`sync-guide.md` 遗留的 KV/A 方案话术；文档工具名改为当前环境可用的文件呈现/生图工具，去掉私有人设称呼
- `README.md` 补充 WorkBuddy 安装方式与双端同步数据隐私例外；`.gitignore` 忽略本地 `.hsk/` 发布缓存
- 实测覆盖：全新副本安装、宿主识别 7 组场景、单设备/EdgeOne 双端/联网工作台静态检查与冒烟、同步后端 mock 合并/改密、迭代加功能、WorkBuddy 官方 `workbench_create.py --dry-run`

## v1.5.1 · 2026-12-27

**精简 WorkBuddy 分支：委托内置 `workbuddy-html`，不重复抄宿主文档**
- `SKILL.md` 新增「宿主为 WorkBuddy 时（双端同步分支）」：只保留执行顺序（加载 `workbuddy-html` → 先读它的 `tasks/create.md`、`database/database-sdk-contract.md`、`frontend/database-sdk-examples.md`、`error-handling.md` → 用 `workbench_create.py` / `workbench_publish.py` / `workbench_edit.py`）、发布授权与交付前自查清单；并保留「不要写进本技能的内容」防止后续把 SDK 细节再抄回来
- 明确 `workbuddy-html` 不可用时停下来告诉用户缺能力，不用 `library` 兜底，也不拿存量 HTML / localStorage 硬凑
- 删除 `references/workbuddy-sync-guide.md`（原 7 章长指南）与 `assets/workbuddy-skeleton/index.html`（自造固定列模板），避免与宿主 SDK 规范重复/冲突
- `references/interview-guide.md`、`sync-guide.md`、`deploy-guide.md`、`iterate-guide.md`、`README.md` 改为指向 `SKILL.md` 的短分支
- 宿主识别脚本 `scripts/detect_host.py`、单设备与豆包/其他宿主流程保持不变

## v1.5.0 · 2026-12-27

**新增宿主识别 + WorkBuddy 双端同步分支**
- 新增 `scripts/detect_host.py`：按技能安装路径、进程链、环境变量名、当前目录综合识别 WorkBuddy / 豆包工作 / 其他，不因本机同时安装两个宿主而误判
- 新增 `references/workbuddy-sync-guide.md`：WorkBuddy 资料库 Page + CSV 在线表方案；表数量按业务实体动态生成（不写死 5 张）；`"db:<key>"` 占位 + `workbench_create.py` 创建并回填真实 databaseId；分页 `startCursor` / `onUpdated` 防抖 / 登录态与发布授权 / 配额与坑点
- 新增 `assets/workbuddy-skeleton/index.html`：可直接运行的 WorkBuddy 云端工作台模板（`Cloud` 适配 `window.__SMART_PAGE__.database`、`Store` 保持原接口、按条写入、250ms 防抖串行队列、300ms `onUpdated` 刷新、本地预览降级、手动备份）；已通过 WorkBuddy 官方 `lint_database_sdk_usage.py` 校验，并在 jsdom 模拟云表中验证双端新增/修改/删除与刷新
- `SKILL.md`：第 0 步识别宿主；第 1 步 Q4 按宿主分流；第 6/7/8-9/10 步增加 WorkBuddy 分支；红线补充「WorkBuddy 分支不走向导 / 不写死表数 / 手不拼链接 / 不擅自 publish」
- `interview-guide.md`、`sync-guide.md`、`deploy-guide.md`、`assets/配置模板.md`、`README.md` 同步说明与分支提示
- 单设备与豆包/其他宿主流程保持不变

## v1.4.0 · 2026-12-22

**新增 AI 能力接入规范 `references/ai-features-guide.md`**
- 工作台内可直连大模型接口：`/models-api/chat`（选题/对话/文案）、`/models-api/gen/generate` + `/models-api/gen/tasks/{id}`（图片/视频/音频异步任务）、`/models-api/models`（公开模型与价格）
- 统一设置页「AI 大模型」卡片：超链接 `https://miheai.com/s/aip`（展示为「大模型服务官网」）+ `type="password"` API Key 输入框，Key 走 `Store.setSecret`
- 默认最便宜可用模型：对话/文案 `deepseekV4`（13 元/百万 Token）、选题 `全能语言模型6.3`（30 元/百万 Token）、图片 `千问3.0pro`（0.45 元/次）、视频 `万相3.0`（0.4 元/秒）、音频 `KFish语音`（0.02 元/20 字）；设置页可下拉切换模型
- 付费安全：提交前确认预估费用、只提交一次、保存任务编号、≥2 秒轮询、超时/断网先查原任务；自动化测试不得调用收费接口
- 同步更新 `SKILL.md`、`api-guide.md`、`build-guide.md`、`feature-library.md`、`配置模板.md`

## v1.3.3 · 2026-12-22

**大模型服务注册登录统一引导到固定超链接**
- `api-guide.md` 新增「大模型服务统一入口」：凡需要 AI 大模型 API Key 的功能，一律引导用户点击超链接 `https://miheai.com/s/aip` 注册/登录，并给出标准引导文案与设置页 HTML 示例（超链接展示为「大模型服务官网」）
- `feature-library.md`、`SKILL.md`、`README.md`、`配置模板.md` 同步该统一入口规则

## v1.3.2 · 2026-12-22

**用户可见文案不带具体 AI 服务商品牌**
- 工作台模板/硬性规范新增：用户可见文案统一用「AI 大模型」「大模型服务」「AI API Key」等中性说法，不写具体服务商品牌名；接口地址、模型 ID、存储键等技术标识保持不动

**修正已发布资源的更新方式**
- 实测 `host --reuse` 可能新建资源导致换链接；改为打包 zip 后 `hsk-cli file-hosting update <zip> --resource-id <id> --yes --format json`，原链接不变

## v1.3.1 · 2026-12-22

**「只在电脑长期用」不发布场景补充按需提醒**
- 明确只在这台电脑长期使用可以不发布、直接保留文件夹双击 `index.html`
- 按场景提醒：整套文件保留、固定浏览器与路径、`file://` 联网功能跨域限制与 `file://`/`127.0.0.1` 存储互不相通、定期导出备份
- 配置模板增加「打开方式」字段

## v1.3.0 · 2026-12-22

**发布流程重写：按决策树引导 + 花生壳 Drop 网络发布**
- 工作台验收通过后，先告知「发布后才能在任意地方打开、查看、操作」，并主动提醒「无论怎么发布，数据都只保存在用户自己的设备里」，再问需不需要发布
- 需要发布时依次询问：用户自己操作 / 技能代发；技能代发再选本机发布 / 网络发布
- 网络发布接入花生壳 Drop：安装 `@aweray/hsk-cli`、首次引导用户打开控制台点「让智能体创建资源」获取 API Key（回聊天窗口粘贴）、干净目录上传、`curl` 验证 200、`--reuse` 更新复用链接
- 明确红线：不跳过三问、不替用户注册、不复述/不落盘 API Key、不上传含个人数据或杂物的目录
- `deploy-guide.md` 重写为完整执行手册；配置模板改为记录发布方式/平台/地址/资源 ID

## v1.2.0 · 2026-08-11

**双端同步改用对象存储，写完立刻能读到**
- 强一致读取：在电脑上改完，掏出手机就是新的，不用等缓存过期
- 首次调用时自动创建存储空间，控制台不需要开通或绑定任何东西
- 代价是同步版的部署方式要从「拖文件夹上传」换成「从 Git 仓库导入」，
  因为依赖只在平台构建时安装。这一点会在用户决定加同步的那一刻就讲清楚，
  而不是等做完了才说
- 单设备用户不受任何影响，部署方式照旧

**数据安全边界写进文档，可直接讲给用户**
- 存储对象没有公开地址，函数之外访问需要账号的 API Token，控制台仅只读浏览
- 对外只有一个同步接口，需用户名 + 密码；密码加盐哈希，明文不落地；
  连续错 5 次锁 5 分钟；存储的键是用户名哈希，浏览时看不出归属
- 同时明确写出不做端到端加密的取舍与后果，并建议私密功能只留本地

**老工作台可以直接升级**
- 说一句「帮我升级一下」即可。数据存在浏览器里、与页面文件分离，换文件不影响
- 修掉一个升级时会静默丢数据的隐患：早期版本的体重、日记、读书记录没有条目标识，
  而合并是按标识做的，升级后一开同步这些历史记录会被跳过。现在启动时自动补齐，
  标识由内容算出，保证两台设备各自迁移得到同一结果，不会产生重复

**其他**
- 验收脚本会拦下漏放依赖声明这类会让函数直接挂掉的疏漏

## v1.1.0 · 2026-08-11

针对「只是手机版界面」和「数据没互通」两个用户反馈。

**桌面版**
- 三档响应式：手机窄侧栏 / ≥700px 侧栏展开成图标配文字 / ≥1100px 卡片两列，超宽屏限宽居中
- 七条审美约束落进 CSS 变量：字号阶梯拉开跨度、留白随视口放大、`--line` 细边框代替投影、
  数字等宽对齐、每页一个英雄元素、行高 1.65
- 四个功能性动画（进场、勾选、切页、toast），全部 ≤260ms，尊重 `prefers-reduced-motion`。
  不做悬停放大、旋转、粒子——一天开十次的工具，炫技动效第十次看就烦

**双端同步（可选）**
- EdgeOne Pages 边缘函数 + KV，不用注册新服务（部署时账号已就绪），同域名无跨域
- 用户名定位数据 + 密码验证身份，两层分离，所以改密码不用搬数据
- 密码 hash + salt 存服务端，前端无可扒凭据；连续失败 5 次锁 5 分钟
- 三条设计红线：本地优先、绝不轮询、推送防抖，均有自动测试盯着

**修掉一个会丢数据的隐患**
- `Store.set` 整包覆盖在双端下会让后上传的一方吞掉另一方的改动
- 改为按条目合并：每条带修改时间、删除留墓碑、`mergeList` 按 id 取时间新的
- 计数器改成事件列表存储——一个数字没法正确合并（取大值会丢、相加会重复）

**成果卡**
- 周复盘页 + 一键生成图卡，只含汇总数字不含具体记录内容

**验收**
- 静态检查新增：响应式、审美约束、同步完整性、**定时轮询检测**、Store 用法
- 冒烟测试新增 6 条双端断言，全套 15 项

## v1.0.0 · 2026-07-31

首个发布版本。

**核心能力**
- 10 步引导流程，4 道显性检查点（功能清单 / 风格定版 / 确认单 / 本地验收）
- 8 套预置风格包 + 真实 HTML 预览（不用生图模型画假效果图）
- 三文件极小工程（index.html + manifest.json + icon.png），支持 PWA 加桌面
- 数据只存 localStorage，公网部署的只是空壳；内置备份提醒
- 迭代入口：产出《工作台配置.md》，第二次改动不用重新访谈

**工程质量**
- 静态检查脚本：占位符残留、分区标记闭合、iOS 字号、API key 泄漏、CDN 引用
- 冒烟测试脚本：无头 DOM 真跑一遍，抓 route 悬空、XSS 转义缺失、备份带出 key
- 失败分支覆盖访谈卡壳、脚本跑不动、部署卡住三段，五处重试上限
- 跨平台处理：`<py>` 探测、路径加引号、PowerShell 不用 `&&`
