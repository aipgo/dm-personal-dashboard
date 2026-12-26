#!/usr/bin/env python3
"""
个人工作台验收脚本。

  python3 validate_dashboard.py <工作台目录>

查的都是肉眼容易漏、但用户会真实踩到的问题：
占位符没替换、分区标记不闭合、绕过 Store 直接碰 localStorage、
输入框字号小于 16px（iOS 会放大整页）、图片没压缩就存、
manifest 和 html 对不上、API key 可能进了备份。
"""
import json, os, re, sys

RED, YEL, GRN, DIM, END = "\033[31m", "\033[33m", "\033[32m", "\033[2m", "\033[0m"
errors, warns = [], []


def err(msg, detail=""):
    errors.append((msg, detail))


def warn(msg, detail=""):
    warns.append((msg, detail))


def check_files(d):
    for f in ("index.html", "manifest.json"):
        if not os.path.exists(os.path.join(d, f)):
            err(f"缺少 {f}")
    if not os.path.exists(os.path.join(d, "icon.png")):
        warn("缺少 icon.png", "加到手机桌面后图标会是一张白纸")


def check_placeholders(d):
    for root, _, files in os.walk(d):
        if "node_modules" in root:
            continue
        for fn in files:
            if not fn.endswith((".html", ".json", ".js", ".md")):
                continue
            p = os.path.join(root, fn)
            try:
                txt = open(p, encoding="utf-8").read()
            except (UnicodeDecodeError, OSError):
                continue
            # 配置文件里的 {{}} 是模板正常内容，跳过
            if fn == "工作台配置.md":
                continue
            hits = set(re.findall(r"\{\{[^}]{1,40}\}\}", txt))
            if hits:
                rel = os.path.relpath(p, d)
                err(f"{rel} 里还有没替换的占位符",
                    "、".join(sorted(hits)[:6]) + ("…" if len(hits) > 6 else ""))


def check_sections(html):
    starts = re.findall(r"====\s*功能：(.+?)\s*START\s*====", html)
    ends = re.findall(r"====\s*功能：(.+?)\s*END\s*====", html)
    for name in set(starts) | set(ends):
        if starts.count(name) != ends.count(name):
            err(f"功能「{name}」的分区标记没闭合",
                f"START × {starts.count(name)}，END × {ends.count(name)}")
    if not starts:
        warn("一个功能分区标记都没有", "以后迭代时 AI 定位不到功能，改起来容易出错")
    if "功能：示例" in html:
        err("示例功能没删干净", "搜 ==== 功能：示例 ==== 把 HTML 和 JS 两段都删掉")


def check_store(html):
    # 排除 Store 内部实现（driver 里那几行是允许的）
    body = re.sub(r"const Store = \(\(\) => \{.*?\n\}\)\(\);", "", html, flags=re.S)
    bad = re.findall(r"localStorage\.(getItem|setItem|removeItem)", body)
    if bad:
        err(f"有 {len(bad)} 处直接调用 localStorage", "必须走 Store.get/set，否则以后没法平滑上云")


def check_mobile(html):
    if "viewport" not in html:
        err("缺少 viewport meta", "手机上会以桌面宽度渲染")
    elif "width=device-width" not in html:
        err("viewport 没有 width=device-width")
    if "viewport-fit=cover" not in html:
        warn("viewport 缺 viewport-fit=cover", "全面屏上安全区不生效")

    # 输入框字号
    for m in re.finditer(r"font-size\s*:\s*(\d+(?:\.\d+)?)px", html):
        size = float(m.group(1))
        if size >= 16:
            continue
        # 只关心可能作用在输入控件上的规则
        chunk = html[max(0, m.start() - 260):m.start()]
        rule = chunk.rsplit("}", 1)[-1]
        if re.search(r"\b(input|textarea|select)\b", rule):
            err(f"输入框 font-size 只有 {size:g}px",
                "小于 16px 时 iOS 会自动放大整个页面且退不回去")

    if "safe-area-inset-bottom" not in html:
        warn("没用 env(safe-area-inset-bottom)", "全面屏底部横条会盖住内容")


def check_images(html):
    if re.search(r"readAsDataURL", html) and "compressImage" not in html:
        err("有图片转 base64 但没走 Util.compressImage",
            "手机原图几张就撑爆 localStorage，届时所有功能一起失效")
    for m in re.finditer(r'src\s*=\s*["\']https?://([^/"\']+)', html):
        host = m.group(1)
        if "cdn" in host or "unpkg" in host or "jsdelivr" in host:
            warn(f"引用了外部 CDN：{host}", "国内访问会明显变慢，能内联就内联")


def check_secrets(html):
    if "setSecret" in html or "getSecret" in html:
        if "dmdash$secret:" not in html:
            err("用了 Secret 接口但找不到独立命名空间", "key 可能会被导出进备份文件")
        # exportAll 必须只导出普通命名空间
        m = re.search(r"exportAll\(\)\s*\{(.*?)\n\s{4}\}", html, re.S)
        if m and "SEC" in m.group(1):
            err("exportAll 里出现了 SEC", "备份文件会带上 API key，用户转发时会泄漏")
    # 硬编码 key 的粗略嗅探
    for m in re.finditer(r'["\'](sk-[A-Za-z0-9_\-]{16,})["\']', html):
        err("代码里疑似硬编码了 API key", m.group(1)[:12] + "…（必须改成让用户在设置页填）")


def check_routes(html):
    ids = re.findall(r'id\s*=\s*["\']page-([\w-]+)["\']', html)
    routes = re.findall(r"id\s*:\s*['\"]([\w-]+)['\"]", html)
    routes = [r for r in routes if r in ids or f"page-{r}" not in html]
    missing = [r for r in set(routes) if r not in ids]
    orphan = [i for i in set(ids) if i not in routes]
    if missing:
        err("routes 里有页面不存在", "、".join(missing))
    if orphan:
        warn("有页面没挂到 routes 上（侧边栏点不到）", "、".join(orphan))
    if "settings" not in ids:
        err("没有设置页", "备份功能必须有，否则用户丢数据无法恢复")
    n = len(ids)
    if n > 9:
        warn(f"侧边栏有 {n} 个功能", "超过 9 个在手机上会挤到要滚动，建议合并")


def check_manifest(d, html):
    p = os.path.join(d, "manifest.json")
    if not os.path.exists(p):
        return
    try:
        m = json.load(open(p, encoding="utf-8"))
    except json.JSONDecodeError as e:
        err("manifest.json 不是合法 JSON", str(e))
        return
    for k in ("name", "short_name", "start_url", "display", "icons"):
        if not m.get(k):
            err(f"manifest.json 缺少 {k}")
    if m.get("display") != "standalone":
        warn("manifest display 不是 standalone", "加到桌面后会带浏览器地址栏，不像 App")
    if len(m.get("short_name", "")) > 6:
        warn(f"short_name「{m['short_name']}」偏长", "桌面图标下面会显示成省略号，建议 ≤4 字")
    if 'rel="manifest"' not in html and "rel='manifest'" not in html:
        err("index.html 没有引用 manifest.json")
    if "apple-touch-icon" not in html:
        err("缺少 apple-touch-icon", "iOS 加到桌面后图标会是页面截图，很难看")
    if "apple-mobile-web-app-capable" not in html:
        warn("缺少 apple-mobile-web-app-capable", "iOS 上加桌面后不会全屏")


def check_responsive(html):
    """桌面版：没有媒体查询就等于「手机版放大」"""
    mq = re.findall(r"@media\s+[^{]{3,}\{", html)
    if not mq:
        err("没有任何媒体查询", "电脑上打开就是手机版被拉伸放大，这是用户反馈最多的问题")
        return
    n = len(mq)
    if n < 2:
        warn(f"只有 {n} 个媒体查询", "至少要有平板（≥700px 侧栏展开）和桌面（≥1100px 卡片多列）两档")
    if not re.search(r"@media\s*\(\s*prefers-reduced-motion", html):
        warn("没有尊重 prefers-reduced-motion", "用户在系统里关了动效，页面还在动")


def check_aesthetics(html):
    """七条审美约束里能静态检查的几条"""
    if "--line" not in html:
        warn("没有定义 --line", "卡片应该用 1px 细边框，不用投影——这是现代感最关键的一条")
    if "tabular-nums" not in html:
        warn("数字没有用等宽", "加 class=\"num\" 让金额时间对齐，成本几乎为零，效果很明显")
    if 'class="hero"' not in html and "class='hero'" not in html:
        warn("没有英雄元素", "每页该有一个明显最大的数字或标题，其余退后。没有主角的页面是一盘散沙")
    for m in re.finditer(r"--fs-hero\s*:\s*(\d+)px", html):
        if int(m.group(1)) < 32:
            warn(f"--fs-hero 只有 {m.group(1)}px", "英雄元素至少要是正文的两倍以上才撑得起层次")


def check_sync(d, html):
    """双端同步：要么完整，要么干净删掉，不能剩半截"""
    fn = os.path.join(d, "edge-functions", "api", "sync.js")
    has_fn = os.path.exists(fn)
    has_front = "const Sync" in html
    # 看真实 DOM 元素，不要被 Settings.renderSync 里的 getElementById('syncCard') 误导
    has_card = re.search(r'id\s*=\s*["\']syncCard["\']', html) is not None

    if os.path.exists(os.path.join(d, "functions")):
        err("目录名叫 functions", "EdgeOne Pages 要求的是 edge-functions/，叫 functions/ 路由不会生效")

    if has_fn != has_front:
        err("同步只做了一半",
            f"边缘函数{'在' if has_fn else '缺'}，前端 Sync 模块{'在' if has_front else '缺'}。"
            "要么两者都有，要么两者都删（单设备用户）")
    if has_front and not has_card:
        warn("有 Sync 模块但设置页没有同步卡片", "用户没有入口开启同步")
    if not has_front and has_card:
        err("设置页留着同步卡片但没有 Sync 模块", "点按钮会报错。单设备用户要把卡片一起删掉")

    if has_fn:
        src = open(fn, encoding="utf-8").read()
        is_blob = "@edgeone/pages-blob" in src

        if is_blob:
            # Blob 版靠 npm 依赖，而拖拽上传不会跑 npm install —— 少了 package.json 必挂
            pkg = os.path.join(d, "package.json")
            if not os.path.exists(pkg):
                err("用了 Blob 同步但工程根目录没有 package.json",
                    "平台构建时不会安装 @edgeone/pages-blob，函数一调就报找不到模块。"
                    "从 assets/skeleton/package.json 复制一份过来，"
                    "并且项目必须是「从 Git 仓库导入」的——拖拽上传不触发构建")
            else:
                try:
                    if "@edgeone/pages-blob" not in json.load(open(pkg, encoding="utf-8")).get("dependencies", {}):
                        err("package.json 里没有声明 @edgeone/pages-blob", "依赖装不上")
                except Exception as e:
                    err("package.json 解析失败", str(e))
            if "getStore" not in src:
                err("Blob 版边缘函数里找不到 getStore", "没有拿到存储实例")
            if "strong" not in src:
                warn("Blob 读取没有用强一致",
                     "选 Blob 的理由之一就是改完立刻能读到。加 consistency: 'strong'")
        else:
            if "DASH_KV" not in src:
                err("边缘函数里找不到 DASH_KV",
                    "这是 KV 版后端但没绑定变量名。注意 KV 目前只对企业套餐开放，"
                    "个人账号请换回默认的 Blob 版（assets/skeleton/ 里那份）")

        if "crypto.subtle" not in src:
            warn("密码似乎没有做 hash", "云端不能存明文密码")
        if "onRequestPost" not in src and "onRequest" not in src:
            err("边缘函数没有导出 handler", "需要 export async function onRequestPost(context)")


def check_no_polling(html):
    """轮询会烧掉免费额度，必须挡住"""
    for m in re.finditer(r"setInterval\s*\(", html):
        body = html[m.end():m.end() + 400]        # 往后看一段，别用 [^)] 那会被箭头函数截断
        if re.search(r"fetch|Sync\.(pull|push)|/api/sync", body):
            err("检测到定时轮询同步接口",
                "每 30 秒轮一次，一台设备一个月就是 8 万多次函数调用。"
                "只允许在「打开时 / 切回前台 / 手动刷新」拉取")
    # 直接在改动处 push 而不走防抖，会让勾 10 个待办变成 10 次请求
    if "Sync.push()" in html and "Sync.schedule" not in html:
        warn("直接调用了 Sync.push 但没用 schedule 防抖",
             "连续操作会变成多次请求，应该走 Sync.schedule() 合并")


def check_store_usage(html):
    """数组型数据必须走 upsert，用 set 整包覆盖在双端下会丢数据"""
    if "const Sync" not in html:
        return   # 单设备不涉及合并，整包覆盖没问题
    if "upsert" not in html:
        warn("开了同步但没用 Store.upsert",
             "数组型数据用 Store.set 整包覆盖，双端下后上传的会吞掉另一端的改动")
    if "softDelete" not in html and "_d" not in html:
        warn("没有软删除（墓碑）", "直接删除的条目会被另一端同步回来「复活」")


def check_size(d):
    p = os.path.join(d, "index.html")
    if not os.path.exists(p):
        return
    lines = sum(1 for _ in open(p, encoding="utf-8"))
    if lines > 1500:
        warn(f"index.html 已经 {lines} 行", "建议按 build-guide.md 拆分到 features/，否则后续迭代容易改错地方")


def main():
    if len(sys.argv) < 2:
        sys.exit("用法：python3 validate_dashboard.py <工作台目录>")
    d = sys.argv[1]
    if not os.path.isdir(d):
        sys.exit(f"不是目录：{d}")

    check_files(d)
    check_placeholders(d)

    p = os.path.join(d, "index.html")
    if os.path.exists(p):
        html = open(p, encoding="utf-8").read()
        for fn in (check_sections, check_store, check_mobile,
                   check_images, check_secrets, check_routes,
                   check_responsive, check_aesthetics, check_no_polling,
                   check_store_usage):
            fn(html)
        check_sync(d, html)
        check_manifest(d, html)
    else:
        check_manifest(d, "")
    check_size(d)

    print()
    if errors:
        print(f"{RED}✗ {len(errors)} 个问题必须修{END}")
        for m, det in errors:
            print(f"  {RED}·{END} {m}")
            if det:
                print(f"    {DIM}{det}{END}")
    if warns:
        print(f"{YEL}! {len(warns)} 个建议{END}")
        for m, det in warns:
            print(f"  {YEL}·{END} {m}")
            if det:
                print(f"    {DIM}{det}{END}")
    if not errors and not warns:
        print(f"{GRN}✓ 全部通过{END}")
    elif not errors:
        print(f"\n{GRN}✓ 没有阻塞问题，可以交付{END}")
    print()
    sys.exit(1 if errors else 0)


if __name__ == "__main__":
    main()
