CHAPTER = {
    "id": 3,
    "title": "实战篇",
    "subtitle": "与后端协作",
    "summary": "页面函数 fetch Flask 后端：会话 Cookie、签名下单与异步客户端。",
    "tone": "rose",
    "levels": [
        {
            "number": 11,
            "title": "会话与 Cookie · 加密登录",
            "subtitle": "页面函数 fetch 后端，Cookie 记住你是谁",
            "difficulty": 3,
            "target": "/login",
            "target_label": "登录页 /login",
            "functions": ["AppAuth.login", "AppAuth.me"],
            "tags": ["fetch", "Flask session", "401 映射"],
            "mission": """<p>注册 <code>authLogin</code> 与 <code>authMe</code>，走完「未登录 → 登录成功 → 查询会话 → 错密码」的完整流程，并到后端记录里核对。</p>""",
            "knowledge": [
                "<code>AppAuth.login(username, password)</code> 先用确定性编码加密密码，再 <code>fetch POST /api/login</code>，返回 <code>{status, ...body}</code>；成功时 Flask 写入 session Cookie。",
                "同一标签页后续调用 <code>AppAuth.me()</code> 发出 <code>fetch GET /api/me</code> 会自动带上 Cookie，因此能读到 <code>user: \"demo\"</code>。",
                "这两个页面函数把非 2xx 响应也封装成普通对象返回，方便观察 <code>status</code> 与 <code>error.code</code>；其它函数若返回非 2xx，SDK 会按错误码映射成 <code>RemoteError</code>。",
            ],
            "steps": [
                "打开 <a href=\"/login\">/login</a>，注册 <code>authLogin</code>（path <code>AppAuth.login</code>）与 <code>authMe</code>（path <code>AppAuth.me</code>），模式均为 <code>http://127.0.0.1/login*</code>。",
                """运行示例：<pre data-lang="python">from chrome_jsrpc import JsrpcClient

with JsrpcClient(\"http://127.0.0.1:8899\", token=\"my-secret\") as client:
    print(client.call(\"authMe\"))
    print(client.call(\"authLogin\", \"demo\", \"range-pass\"))
    print(client.call(\"authMe\"))
    print(client.call(\"authLogin\", \"demo\", \"wrong\"))</pre>""",
                "查看后端记录：<code>curl http://127.0.0.1:8787/api/records</code>。",
            ],
            "acceptance": [
                "第一次 <code>authMe()</code> → <code>{status: 200, ok: true, user: None}</code>。",
                "<code>authLogin(\"demo\", \"range-pass\")</code> → <code>{status: 200, ok: true, user: \"demo\"}</code>；随后 <code>authMe()</code> → <code>user: \"demo\"</code>。",
                "错密码 <code>authLogin(\"demo\", \"wrong\")</code> → <code>status 401</code>、<code>error.code == \"BAD_CREDENTIALS\"</code>。",
                "<code>/api/records</code> 的 <code>logins</code> 里出现 demo 成功与失败各一条。",
            ],
            "hint": """<p>固定账户：<code>demo</code> / <code>range-pass</code>。登录页的「登录」按钮也会调用同一个 <code>AppAuth.login</code>，可在页面上直接对照结果。</p>""",
            "answer": """<pre data-lang="python">assert client.call("authMe") == {"status": 200, "ok": True, "user": None}
assert client.call("authLogin", "demo", "range-pass") == {"status": 200, "ok": True, "user": "demo"}
assert client.call("authMe") == {"status": 200, "ok": True, "user": "demo"}
bad = client.call("authLogin", "demo", "wrong")
assert bad["status"] == 401 and bad["error"]["code"] == "BAD_CREDENTIALS"</pre>""",
        },
        {
            "number": 12,
            "title": "签名的责任 · 下单校验",
            "subtitle": "页面内签名，后端验证每一笔订单",
            "difficulty": 3,
            "target": "/checkout",
            "target_label": "下单页 /checkout",
            "functions": ["CheckoutCrypto.submitOrder"],
            "tags": ["页面内签名", "/api/orders", "BAD_SIGNATURE"],
            "mission": """<p>注册 <code>checkoutSubmit</code>（path <code>CheckoutCrypto.submitOrder</code>，模式 <code>http://127.0.0.1/checkout*</code>），提交一笔订单并在后端记录里确认。</p>""",
            "knowledge": [
                "页面内 <code>sign(orderId, amount)</code> 计算 <code>\"sig:\" + encode(orderId + \":\" + String(amount), \"order\")</code>，再 POST <code>/api/orders</code>。",
                "服务端用同一算法复算签名并校验，通过后记录订单；签名不符返回 <code>400 BAD_SIGNATURE</code>。",
                "<code>amount</code> 只接受整数或字符串（保证 JS <code>String(amount)</code> 与 Python 复算一致）；传浮点数会被 <code>400 BAD_REQUEST</code> 拒绝。",
            ],
            "steps": [
                "打开 <a href=\"/checkout\">/checkout</a>，注册 <code>checkoutSubmit</code>。",
                "调用：<code>client.call(\"checkoutSubmit\", \"ord-l12\", 3)</code>。",
                "查看后端订单：<code>curl http://127.0.0.1:8787/api/orders</code>。",
            ],
            "acceptance": [
                "返回 <code>{status: 200, ok: true, orderId: \"ord-l12\", signature: \"sig:NSg+dzZraH9pG2kmNSg+Pyg=\"}</code>。",
                "<code>/api/orders</code> 中包含 <code>ord-l12</code> 且签名一致。",
                "能说明为什么金额参数只接受整数或字符串（跨语言复算一致性）。",
            ],
            "hint": """<p>签名公式与 <code>AppCrypto.encrypt</code> 共用同一个确定性编码函数；可以在 <code>scripts/e2e/range_expect.py</code> 用 <code>expected_order_signature(\"ord-l12\", 3)</code> 复算。</p>""",
            "answer": """<pre data-lang="python">order = client.call("checkoutSubmit", "ord-l12", 3)
assert order == {
    "status": 200,
    "ok": True,
    "orderId": "ord-l12",
    "signature": "sig:NSg+dzZraH9pG2kmNSg+Pyg=",
}</pre>""",
        },
        {
            "number": 13,
            "title": "并发双线 · 异步客户端",
            "subtitle": "AsyncJsrpcClient 与多批并发",
            "difficulty": 3,
            "target": "/login",
            "target_label": "登录页 /login",
            "functions": ["rangeEncrypt"],
            "tags": ["AsyncJsrpcClient", "asyncio.gather", "批量并发"],
            "mission": """<p>用异步客户端完成单条调用、10 项批量，并用 <code>asyncio.gather</code> 并发提交两批，感受异步 API 的写法与收益。</p>""",
            "knowledge": [
                "<code>AsyncJsrpcClient</code> 的构造参数与方法签名与同步版一致，方法均为协程，配合 <code>async with</code> / <code>await</code> 使用。",
                "<code>asyncio.gather</code> 并发多个 <code>await client.batch(...)</code> 时，每批仍是一次 HTTP 往返、页面内顺序执行；并发发生在多批之间。",
                "SDK 不会自动重试；并发时请自行确认页面函数幂等性与整体超时（可用 <code>timeout_ms</code> 限定每批）。",
            ],
            "steps": [
                "沿用 L01 注册的 <code>rangeEncrypt</code>，保持 <code>/login</code> 标签页打开。",
                """运行异步示例：<pre data-lang="python">import asyncio
from chrome_jsrpc import AsyncJsrpcClient

async def main():
    async with AsyncJsrpcClient(\"http://127.0.0.1:8899\", token=\"my-secret\") as client:
        print(await client.health())
        print(await client.call(\"rangeEncrypt\", \"async-hello\", \"k2\"))
        values = await client.batch(\"rangeEncrypt\", [[f\"a-{i}\", \"kk\"] for i in range(10)])
        print(len(values))
        batches = [[[\"b1\", \"k\"], [\"b2\", \"k\"]], [[\"b3\", \"k\"], [\"b4\", \"k\"]]]
        results = await asyncio.gather(*(client.batch(\"rangeEncrypt\", b) for b in batches))
        print(results)

asyncio.run(main())</pre>""",
            ],
            "acceptance": [
                "异步单条结果等于 <code>expected_encrypt(\"async-hello\", \"k2\")</code>。",
                "10 项批量返回 10 个结果且逐项与复算一致。",
                "<code>gather</code> 两批结果各含 2 项，与输入顺序一一对应。",
            ],
            "hint": """<p>页面内仍然是顺序执行；异步并发的意义在于调用方可以同时发起多批、等待多个 HTTP 往返。</p>""",
            "answer": """<pre data-lang="python">import asyncio
from chrome_jsrpc import AsyncJsrpcClient

async def main():
    async with AsyncJsrpcClient("http://127.0.0.1:8899", token="my-secret") as client:
        assert await client.call("rangeEncrypt", "async-hello", "k2") == expected_encrypt("async-hello", "k2")
        items = [[f"a-{i}", "kk"] for i in range(10)]
        assert await client.batch("rangeEncrypt", items) == [expected_encrypt(d, k) for d, k in items]

asyncio.run(main())</pre>""",
        },
    ],
}
