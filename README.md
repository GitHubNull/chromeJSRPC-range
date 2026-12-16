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

## 页面

| 页面 | 地址 | 说明 |
| --- | --- | --- |
| 目录 | `/` | 导航、函数与 API 目录、注册示例；页面会 fetch `/api/health` 展示后端状态 |
| 登录页 | `/login` | 登录表单调用 `AppAuth.login`（加密后 POST `/api/login`）；暴露 `AppCrypto` 基础函数与 `RangeValues.serialize` |
| 下单页 | `/checkout` | 下订单表单调用 `CheckoutCrypto.submitOrder`（签名后 POST `/api/orders`），并列出后端已记录订单 |
| 严格 CSP 页 | `/strict` | 响应头 `Content-Security-Policy` 无 `unsafe-eval`（仅同源外部脚本）；path 可用，expression 报 `INVALID_CODE` |
| iframe 限制页 | `/frame` | 顶层 `RangeFrame.where()`；iframe 子页 `/frame-child` 独有 `RangeFrame.childOnly()` |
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
| `GET /api/orders` | `200 {"ok":true,"orders":[{orderId,amount,signature}...]}` |
| `GET /api/records` | `200 {"ok":true,"logins":[{username,ok}...],"orders":[...]}` |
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
2. 打开 `/login`、`/checkout`、`/strict`、`/frame`、`/tabs-active?slot=red|blue`、`/tabs-order?slot=green|yellow`，校验各命名空间、`StrictCrypto.evalBlocked === true`、iframe 子 frame 独有 `childOnly`、标签页状态（red active、黄页 `lastAccessed` 晚于绿页）；
3. 通过扩展 UI 创建上表 15 条注册（全部走弹窗），调用 `scripts/e2e/sdk_check.py` 断言同步/异步、批量、失败隔离、序列化、CSP、iframe、超时、标签页与后端交互；
4. SDK 验收后直接请求 `GET /api/orders` 与 `GET /api/records`，核对订单与登录尝试确实到达后端（证明“页面函数 → 后端”与“SDK → relay → 扩展 → 页面”两条链路同时生效）。

新增/修改靶场函数或接口时，需同步主仓库 `scripts/e2e/sdk_check.py`、`scripts/e2e/range_expect.py`、`scripts/e2e/lib/scenario.mjs` 及相关文档。

## 已知限制

- 严格 CSP 页仅用于验证表达式的 `INVALID_CODE`；`path` 模式不受 CSP 影响。
- chromeJSRPC 扩展只向主 frame 注入执行器，iframe 子页函数不能直接按顶层路径访问（`frame-child` 场景固化此限制）。
- `AppCrypto.delay` 超时后返回 `TIMEOUT`，但页面内的定时等待仍会继续到结束（不阻塞后续调用）。
- 后端状态（session、订单、登录尝试）存于内存，仅用于测试；`uv run python server.py` 为 Flask 开发服务器，不要用于生产或对外暴露。
- 金额参数仅支持整数或字符串（保证 JS `String(amount)` 与 Python 复算一致）；传入浮点数会被 `400 BAD_REQUEST` 拒绝。
