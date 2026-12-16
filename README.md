![chromeJSRPC 分级靶场宣传横幅](assets/readme-banner.png)

# chromeJSRPC-range —— chromeJSRPC 测试目标靶场

chromeJSRPC 的测试靶场：一个自带 **Flask 后端** 的小型多页 Web 应用，页面暴露可按 `path` / `expression` 模式远程调用的 JS 函数，并演示与后端的真实交互（加密登录、签名下单、会话 Cookie、后端记录）。主仓库 `chromeJSRPC` 以 git submodule 将其挂在 `test/` 目录，全链路 E2E（`scripts/e2e/run_e2e.mjs`）直接以它为被测目标页。

## 启动

要求 Python ≥ 3.10 与 [uv](https://docs.astral.sh/uv/)（虚拟环境建在本仓库的 `.venv/`，不污染系统 Python）。

```bash
cd test                      # 在主仓库中是子模块挂载点；在靶场仓库内即仓库根
uv sync                      # 首次安装 Flask（网络受限时先设 https_proxy）
uv run python server.py      # 默认 http://127.0.0.1:8787
# 可选参数：--host 0.0.0.0 --port 9000
```

页面与 API 都在同一进程内，地址默认 `http://127.0.0.1:8787`。健康检查：`curl http://127.0.0.1:8787/api/health`。

## 分级关卡（`/lab/01` – `/lab/15`）

首页 `/` 是「关卡地图」：4 章 15 关由浅入深，面向初学者从入门到深入理解 chromeJSRPC 套件。每关独立页 `/lab/NN` 包含任务简报、知识点、操作步骤、验收标准、折叠提示 / 参考解法、上下关导航与「标记本关完成」按钮。进度保存在浏览器 `localStorage`（键 `jsrpc-range-progress-v1`），首页可一键重置。

| 章节 | 关卡 |
| --- | --- |
| 第 1 章 入门篇 | L01 注册第一个函数、L02 SDK 单条调用、L03 批量与顺序、L04 失败隔离与异常、L05 序列化边界 |
| 第 2 章 进阶篇 | L06 expression 与 Promise、L07 超时语义、L08 严格 CSP、L09 URL 模式与多标签、L10 iframe 边界 |
| 第 3 章 实战篇 | L11 会话与 Cookie、L12 签名下单、L13 异步客户端 |
| 第 4 章 挑战篇 | L14 断点挂载闭包、L15 RSA 登录与文件批量实战 |

关卡内容保存在 `levels_ch1.py` … `levels_ch4.py`，由 `levels.py` 汇总，`server.py` 渲染 `templates/lab.html`；前端交互在 `static/js/progress.js`（进度）、`static/js/code-highlight.js`（零依赖语法高亮）与 `static/js/lab.js`（把 `<pre data-lang="…">` 渲染为语言标签 + 行号 + 高亮代码 + 限高滚动区 + 一键复制的代码块，样式见 `static/code.css`）。原有场景页保留为「自由沙盒」。

## 页面

| 页面 | 地址 | 说明 |
| --- | --- | --- |
| 关卡地图（目录） | `/` | 章节与 15 关卡片、本地进度、自由沙盒入口；页面会 fetch `/api/health` 展示后端状态 |
| 关卡页 | `/lab/01` … `/lab/15` | 每关的简报、知识点、步骤、验收标准、提示 / 参考解法与通关标记；未知编号返回 404 |
| 登录页 | `/login` | 登录表单调用 `AppAuth.login`（加密后 POST `/api/login`）；暴露 `AppCrypto` 基础函数与 `RangeValues.serialize` |
| 下单页 | `/checkout` | 下订单表单调用 `CheckoutCrypto.submitOrder`（签名后 POST `/api/orders`），并列出后端已记录订单 |
| 严格 CSP 页 | `/strict` | 响应头 `Content-Security-Policy` 无 `unsafe-eval`（仅同源外部脚本）；path 可用，expression 报 `INVALID_CODE` |
| iframe 限制页 | `/frame` | 顶层 `RangeFrame.where()`；iframe 子页 `/frame-child` 独有 `RangeFrame.childOnly()` |
| 闭包 RSA 登录（进阶） | `/vault` | 模拟真实站点：`rsaPassword` 藏在组件闭包、不在 `window` 上；2048 位 RSA 加密后由 Flask 私钥解密校验，需调试挂载后才能注册 |
| 标签页识别页（active） | `/tabs-active?slot=red` 等 | `RangeTabs.identify()` 返回 `tab:<slot>`；验证活动标签页优先与 `tab_id` 覆盖 |
| 标签页识别页（order） | `/tabs-order?slot=green` 等 | 同一脚本不同 URL 前缀；验证非活动标签页按 `lastAccessed` 选择 |

## 暴露的页面函数与注册示例

URL 模式不写端口（Chrome match pattern 匹配时忽略端口）。固定账户：`demo` / `range-pass`。

| 建议注册名 | 方式 | 目标（路径 / 表达式） | URL 模式 | 预期 / 用途 |
| --- | --- | --- | --- | --- |
| `rangeEncrypt` | path | `AppCrypto.encrypt` | `http://127.0.0.1/login*` | `this.prefix + encode(data, key)`，如 `encrypt("hello","k1")` → `enc:Mj82NjUmMWs=`；验证 path 与 this 绑定 |
| `rangeEncryptAsync` | expression | `async (data) => window.AppCrypto.encodeAsync(data)` | `http://127.0.0.1/login*` | 等 5ms 后返回 `async:` + Base64(UTF-8)；验证 expression 与 Promise |
| `rangeCheckedDiv` | path | `AppCrypto.checkedDiv` | `http://127.0.0.1/login*` | x=0 抛 `Error("zero not allowed")`，否则 `100/x`；验证批量单项失败隔离 |
| `rangeRejectAsync` | path | `AppCrypto.rejectAsync` | `http://127.0.0.1/login*` | 返回被拒绝的 Promise（`Error("async-boom")`）→ `PAGE_ERROR` |
| `rangeDelay` | path | `AppCrypto.delay` | `http://127.0.0.1/login*` | 等待 ms 后返回 value（缺省 `"slept"`）；配小 `timeout_ms` 验证 `TIMEOUT` |
| `rangeSerialize` | path | `RangeValues.serialize` | `http://127.0.0.1/login*` | 见下方“序列化边界” |
| `authLogin` | path | `AppAuth.login` | `http://127.0.0.1/login*` | **后端交互**：加密密码 POST `/api/login`，返回 `{status, ...body}` |
| `authMe` | path | `AppAuth.me` | `http://127.0.0.1/login*` | **后端交互**：GET `/api/me`，验证会话 Cookie |
| `checkoutSubmit` | path | `CheckoutCrypto.submitOrder` | `http://127.0.0.1/checkout*` | **后端交互**：签名订单 POST `/api/orders`，返回 `{status, ...body}` |
| `strictTag` | path | `StrictCrypto.tag` | `http://127.0.0.1/strict` | 返回 `strict:` + `encode(data, "tag")`；严格 CSP 下 path 可用 |
| `strictExpr` | expression | `(a, b) => a + b` | `http://127.0.0.1/strict` | 严格 CSP 下 `new Function` 被拒 → `INVALID_CODE` |
| `frameWhere` | path | `RangeFrame.where` | `http://127.0.0.1/frame` | 顶层返回 `top` |
| `frameChildOnly` | path | `RangeFrame.childOnly` | `http://127.0.0.1/frame` | 仅 iframe 子页定义，顶层 → `FUNCTION_NOT_FOUND`（只注入主 frame 限制） |
| `tabActive` / `tabOrder` | path | `RangeTabs.identify` | `http://127.0.0.1/tabs-active*` / `http://127.0.0.1/tabs-order*` | 返回 `tab:<slot>` |

其它函数：`CheckoutCrypto.sign(orderId, amount)`（页面内签名）、`AppAuth.logout()`、`RangeTabs` 仅 `identify()`。`RangeCryptoCore` / `StrictCrypto.evalBlocked` 为页面助手，不用于远程注册。

### 进阶场景：`/vault`（闭包内的 2048 位 RSA 加密）

页面模拟真实登录站点的“组件方法闭包”：`static/js/vault.js` 的 IIFE 内定义组件对象，`rsaPassword(plaintext)`、`getLoginData()`、`getLoginId()`、`submitLogin()` 都只挂在组件实例上，**不暴露到 `window`**；直接按 path 注册会得到 `FUNCTION_NOT_FOUND`。固定账户：`vault-user` / `Vault#2026`。

两种接入方式（任选，刷新页面后需重新挂载）：

1. **断点挂 this（推荐，贴近真实站点）**：DevTools → Sources 在 `vault.js` 的 `getLoginData` 中 `var e = this.rsaPassword(...)` 行下断点 → 点击页面登录按钮暂停 → 在暂停 Console 执行 `window.__jsrpcTarget = this;` → 恢复运行。
2. **DOM 调试句柄**（类似 Vue 的 `__vue__`）：Console 执行 `window.__jsrpcTarget = document.querySelector('#vault-app').__component;`。

之后在扩展控制台注册（URL 模式 `http://127.0.0.1/vault*`）：

| 建议注册名 | 方式 | 页面函数路径 | 预期 / 说明 |
| --- | --- | --- | --- |
| `vaultRsa` | path | `__jsrpcTarget.rsaPassword` | 输入明文密码，返回 **512 位十六进制**密文；2048 位 RSAES-PKCS1-v1_5、随机填充，同输入两次密文不同 |
| `vaultLogin` | path | `__jsrpcTarget.submitLogin` | 无参数；读表单（默认 `vault-user` / `Vault#2026`）→ `getLoginData()` → POST `/api/vault/login`，返回 `{status, ...body}`；成功 `{status:200, ok:true, user:"vault-user"}` |

算法：页面 JS 用 `BigInt` 做模幂（`e=65537`）、`crypto.getRandomValues` 生成非零 PS 的 PKCS#1 v1.5 type-2 填充、`TextEncoder` 编码 UTF-8 明文；Flask 用内置私钥 `pow(c, d, n)` 解密并校验填充与账户。密钥为**测试专用**，切勿复用。密文随机，不做固定向量断言，改为断言长度/字符集与后端解密结果。

### 序列化边界（`RangeValues.serialize(kind)`）

| kind | 页面返回值 | 经 chromeJSRPC 回传 |
| --- | --- | --- |
| `undefined` / `func` / `symbol` | undefined / function / Symbol | `null` |
| `bigint` | `9007199254740993n` | `"9007199254740993"` |
| `mixed` | `{ok:true, big:12345678901234567890n, date:Date, nan:NaN, inf:Infinity}` | `{"ok":true,"big":"12345678901234567890","date":"2026-01-02T03:04:05.000Z","nan":null,"inf":null}` |
| `circular` | 自引用对象 | 该项失败 `PAGE_SERIALIZATION` |
| `unicode` | `"中文-😀-range"` | 原样 |

## 后端接口（Flask）

| 接口 | 请求 / 语义 |
| --- | --- |
| `GET /api/health` | `200 {"status":"ok","service":"chromeJSRPC-range"}` |
| `POST /api/login` | `{username, cipher}`；服务端按确定性算法解码 cipher（key 必须等于 username），校验账户；成功设置 Flask session Cookie 并返回 `200 {"ok":true,"user":"demo"}`；失败 `401 {"ok":false,"error":{"code":"BAD_CREDENTIALS",...}}`；字段缺失 `400 BAD_REQUEST` |
| `POST /api/logout` | 清除 session → `200 {"ok":true}` |
| `GET /api/me` | `200 {"ok":true,"user":"demo"\|null}` |
| `POST /api/orders` | `{orderId, amount, signature}`；校验 `signature == "sig:" + encode(orderId + ":" + amount, "order")`；成功记录并返回 `200 {"ok":true,"orderId":...,"signature":...}`；签名不符 `400 {"ok":false,"error":{"code":"BAD_SIGNATURE",...}}`；`amount` 须为整数或字符串 |
| `POST /api/vault/login` | `{username, cipher}`；`cipher` 须为 512 位十六进制 RSA 密文；服务端私钥解密 PKCS#1 v1.5 后校验 `vault-user / Vault#2026`；成功设置会话并返回 `200 {"ok":true,"user":"vault-user"}`，失败/非法密文 `401 {"ok":false,"error":{"code":"BAD_CREDENTIALS",...}}`；字段缺失 `400 BAD_REQUEST` |
| `GET /api/orders` | `200 {"ok":true,"orders":[{orderId,amount,signature}...]}` |
| `GET /api/records` | `200 {"ok":true,"logins":[{username,ok}...],"vaultLogins":[{username,ok}...],"orders":[...]}` |
| `POST /api/reset` | 清空内存记录与 session（手动测试便捷入口） |

状态仅存于内存（进程重启即清空）；CSP 只对 `/strict` 以响应头下发：`default-src 'self'; script-src 'self'; style-src 'self'; connect-src 'self'; object-src 'none'; base-uri 'none'`。

curl 冒烟示例：

```bash
curl -s http://127.0.0.1:8787/api/health
curl -s -X POST http://127.0.0.1:8787/api/orders -H 'content-type: application/json' \
  -d '{"orderId":"ord-e2e-1","amount":3,"signature":"sig:NSg+dz9oP3drf2kbaSY1KD4/KA=="}'
curl -s -c tmp.cookies -X POST http://127.0.0.1:8787/api/login -H 'content-type: application/json' \
  -d '{"username":"demo","cipher":"KDs0PT93KjspKSY+Pzc1"}'
curl -s -b tmp.cookies http://127.0.0.1:8787/api/me
curl -s http://127.0.0.1:8787/api/records
```

## 确定性算法与 Python 复算

`encode(data, key) = base64( XOR 0x5a( encodeURIComponent(String(data)) + "|" + encodeURIComponent(String(key)) ) )`

固定向量（同时用于主仓库 `scripts/e2e/range_expect.py` 的断言）：

| data | key | encode 结果 | 使用位置 |
| --- | --- | --- | --- |
| `hello` | `k1` | `Mj82NjUmMWs=` | `AppCrypto.encrypt("hello","k1")` → `enc:Mj82NjUmMWs=` |
| `range-pass` | `demo` | `KDs0PT93KjspKSY+Pzc1` | 登录成功 cipher |
| `ord-e2e-1:3` | `order` | `NSg+dz9oP3drf2kbaSY1KD4/KA==` | 订单签名 `sig:NSg+dz9oP3drf2kbaSY1KD4/KA==` |
| `csp-ok` | `tag` | `OSkqdzUxJi47PQ==` | `StrictCrypto.tag("csp-ok")` → `strict:OSkqdzUxJi47PQ==` |
| `世界-ok` | `key` | `fx9ufxhif2Nsfx9tf2Nvf2IZdzUxJjE/Iw==` | Unicode 编码 |

Python 复算：

```python
import base64, urllib.parse

def range_encode(data: str, key: str) -> str:
    quote = lambda s: urllib.parse.quote(s, safe="-_.!~*'()")  # = JS encodeURIComponent
    text = quote(data) + "|" + quote(key)
    return base64.b64encode(bytes(ord(ch) ^ 0x5A for ch in text)).decode("ascii")
```

服务端 `server.py` 的 `range_encode` / `range_decode` 即此算法；`AppCrypto.encodeAsync` 使用 `btoa(unescape(encodeURIComponent(String(data))))`（与主仓库既有 E2E 断言一致）。

## 与主仓库 E2E 的契约

主仓库 `scripts/e2e/run_e2e.mjs` 会：

1. 以 `uv run --project test python test/server.py --host 127.0.0.1 --port <free>` 启动本服务并轮询 `/api/health`；
2. 打开 `/login`、`/checkout`、`/strict`、`/frame`、`/vault`、`/tabs-active?slot=red|blue`、`/tabs-order?slot=green|yellow`，校验各命名空间、`StrictCrypto.evalBlocked === true`、iframe 子 frame 独有 `childOnly`、`/vault` 先无任何全局入口后模拟挂载（`window.__jsrpcTarget = document.querySelector('#vault-app').__component`）、标签页状态（red active、黄页 `lastAccessed` 晚于绿页）；
3. 校验分级关卡：`/lab/01`…`/lab/15` 全部 200、`/lab/16` 为 404；关卡地图渲染 15 张关卡卡与 4 个章节；在 `/lab/01` 点击「标记本关完成」后首页进度变为 `已完成 1 / 15`、第 1 章 `1 / 5`、卡片切换已完成态，点击「重置进度」回到 0；关卡页代码块生成语言标签、行号、语法高亮 token 与复制按钮；
4. 通过扩展 UI 创建 17 条注册（全部走弹窗，含 `vaultRsa`/`vaultLogin`），调用 `scripts/e2e/sdk_check.py` 断言同步/异步、批量、失败隔离、序列化、CSP、iframe、超时、标签页、闭包 RSA（512 位十六进制、随机填充）与后端交互；
5. SDK 验收后直接请求 `GET /api/orders`、`GET /api/records` 并补发一次错误密文的 `/api/vault/login`：核对订单签名、普通登录尝试、RSA 登录成功/失败记录确实到达后端（证明“页面函数 → 后端”与“SDK → relay → 扩展 → 页面”两条链路同时生效）。

新增/修改靶场函数或接口时，需同步主仓库 `scripts/e2e/sdk_check.py`、`scripts/e2e/range_expect.py`、`scripts/e2e/lib/scenario.mjs` 及相关文档。

## 已知限制

- 严格 CSP 页仅用于验证表达式的 `INVALID_CODE`；`path` 模式不受 CSP 影响。
- chromeJSRPC 扩展只向主 frame 注入执行器，iframe 子页函数不能直接按顶层路径访问（`frame-child` 场景固化此限制）。
- `/vault` 的 `rsaPassword` 等函数在组件闭包内，页面本身不向 `window` 暴露；刷新或跳转后手动挂载的 `window.__jsrpcTarget` 会失效，需要重新挂载；密钥为测试专用。
- `AppCrypto.delay` 超时后返回 `TIMEOUT`，但页面内的定时等待仍会继续到结束（不阻塞后续调用）。
- 后端状态（session、订单、登录尝试）存于内存，仅用于测试；`uv run python server.py` 为 Flask 开发服务器，不要用于生产或对外暴露。
- 金额参数仅支持整数或字符串（保证 JS `String(amount)` 与 Python 复算一致）；传入浮点数会被 `400 BAD_REQUEST` 拒绝。
