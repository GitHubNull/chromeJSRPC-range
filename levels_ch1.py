CHAPTER = {
    "id": 1,
    "title": "入门篇",
    "subtitle": "跑通第一次远程调用",
    "summary": "从连接扩展到第一条 SDK 调用：path 模式、批量、错误隔离与返回值序列化。",
    "tone": "jade",
    "levels": [
        {
            "number": 1,
            "title": "初识 · 注册第一个函数",
            "subtitle": "让扩展第一次替你触达页面函数",
            "difficulty": 1,
            "target": "/login",
            "target_label": "登录页 /login",
            "functions": ["AppCrypto.encrypt"],
            "tags": ["扩展控制台", "path 模式", "试跑"],
            "mission": """<p>打开靶场登录页，把页面上最简单的全局函数 <code>AppCrypto.encrypt</code> 注册到扩展里，并用「试跑」完成第一次调用。</p>""",
            "knowledge": [
                "<b>扩展控制台</b>：点击工具栏扩展图标打开 <code>app.html</code>，「连接设置」里填写 relay 地址与 Token。",
                "<b>函数注册</b>：函数名是 SDK 调用时使用的名字；URL 匹配模式写目标<em>标签页</em>的 URL（如 <code>http://127.0.0.1/login*</code>），不写端口。",
                "<b>path 模式</b>：从 <code>globalThis</code> 按点分路径取值，并以父对象为 <code>this</code> 调用——所以 <code>AppCrypto.encrypt</code> 里的 <code>this.prefix</code> 是 <code>\"enc:\"</code>。",
            ],
            "steps": [
                "分别打开靶场 <a href=\"/login\">/login</a> 与扩展控制台，完成连接（relay <code>ws://127.0.0.1:8899/ws/agent</code>，Token 与 relay 启动时一致）。",
                "「函数注册」→ 新增注册：函数名称 <code>rangeEncrypt</code>，URL 匹配模式 <code>http://127.0.0.1/login*</code>，调用方式「全局函数路径」，页面函数路径 <code>AppCrypto.encrypt</code>。",
                "在弹窗底部「试跑」：选择 <code>/login</code> 标签页，参数填 <code>[\"hello\", \"k1\"]</code>，点击试跑。",
            ],
            "acceptance": [
                "试跑结果等于 <code>\"enc:Mj82NjUmMWs=\"</code>。",
                "注册列表与调用记录里都能看到 <code>rangeEncrypt</code>。",
            ],
            "hint": """<p>先确认顶栏出现「已连接 relay」；URL 模式不写端口，路径直接写 <code>AppCrypto.encrypt</code> 即可。</p>""",
            "answer": """<pre data-lang="conf">函数名称：rangeEncrypt
URL 匹配模式：http://127.0.0.1/login*
调用方式：全局函数路径
页面函数路径：AppCrypto.encrypt
试跑参数：["hello", "k1"]
预期结果："enc:Mj82NjUmMWs="</pre>""",
        },
        {
            "number": 2,
            "title": "远程之手 · SDK 单条调用",
            "subtitle": "换一条链路：从 Python 调同一个函数",
            "difficulty": 1,
            "target": "/login",
            "target_label": "登录页 /login",
            "functions": ["rangeEncrypt"],
            "tags": ["Python SDK", "JsrpcClient", "health / agents"],
            "mission": """<p>用 Python SDK 走完整的 <code>SDK → relay → 扩展 → 页面</code> 链路：先确认 relay 与 Agent 状态，再调用 L01 注册的 <code>rangeEncrypt</code>。</p>""",
            "knowledge": [
                "<code>JsrpcClient.call(function, *args)</code>：位置参数即页面函数的实参，返回值是 JSON 反序列化后的 Python 对象。",
                "<code>health()</code> 查 relay 存活与 Agent 数量；<code>agents()</code> 列出每个 Agent 提供的注册函数（<code>name / description / url_pattern</code>）。",
                "调用链：Python SDK → HTTP(Bearer) → Rust relay → WebSocket → 扩展 Service Worker → <code>executeScript</code> 注入页面 MAIN world → 页面函数。",
            ],
            "steps": [
                "保留 L01 的注册，并确保 <code>/login</code> 标签页仍开着。",
                """在仓库根目录运行下面的代码（可保存为 <code>tmp/</code> 下脚本后用 <code>uv run --project src/sdk python 脚本.py</code> 执行）：<pre data-lang="python">from chrome_jsrpc import JsrpcClient

with JsrpcClient(\"http://127.0.0.1:8899\", token=\"my-secret\") as client:
    print(client.health())
    print([f.name for a in client.agents() for f in a.functions])
    print(client.call(\"rangeEncrypt\", \"hello\", \"k1\"))</pre>""",
                "仓库自带示例脚本也可直接跑：<code>uv run --project src/sdk python tmp/try_range.py</code>（若已被删除，按上面片段自建）。",
            ],
            "acceptance": [
                "输出 <code>enc:Mj82NjUmMWs=</code>。",
                "<code>health().agents ≥ 1</code>，<code>agents()</code> 中能看到 <code>rangeEncrypt</code>。",
            ],
            "hint": """<p>Token 必须与 relay 启动参数一致；也可以用环境变量 <code>JSRPC_URL</code> / <code>JSRPC_TOKEN</code> 替代构造参数。</p>""",
            "answer": """<pre data-lang="text">health: Health(status='ok', agents=1, version='0.1.0')
['rangeEncrypt']
enc:Mj82NjUmMWs=</pre>""",
        },
        {
            "number": 3,
            "title": "一次多条 · 批量与顺序",
            "subtitle": "一个 HTTP 往返，页面内逐项 await",
            "difficulty": 1,
            "target": "/login",
            "target_label": "登录页 /login",
            "functions": ["rangeEncrypt"],
            "tags": ["batch", "items", "顺序执行"],
            "mission": """<p>用 <code>batch</code> 一次调用 50 项 <code>[data, key]</code>，核对返回值与输入顺序一一对应。</p>""",
            "knowledge": [
                "批量请求把 <code>items: [[arg...], ...]</code> 一次发给 relay，扩展在页面内<strong>按顺序逐项 await</strong> 后一次性返回。",
                "每项是一个参数数组；直接把字符串数组当 items 会被 SDK 拒绝（避免把 <code>\"abc\"</code> 误拆成三个参数）。",
                "整批共用一个 <code>timeout_ms</code>，前面的慢项会拖住后面的项——超大任务请自行分批。",
            ],
            "steps": [
                "沿用 L01 的 <code>rangeEncrypt</code> 注册。",
                """运行批量调用示例：<pre data-lang="python">from chrome_jsrpc import JsrpcClient

pairs = [(f\"item-{i}\", \"key\") for i in range(50)]
with JsrpcClient(\"http://127.0.0.1:8899\", token=\"my-secret\") as client:
    values = client.batch(\"rangeEncrypt\", [[d, k] for d, k in pairs])
    print(len(values))
    print(values[0], values[-1])</pre>""",
            ],
            "acceptance": [
                "返回值列表长度为 50。",
                "第 i 项等于页面 <code>AppCrypto.encrypt(f\"item-{i}\", \"key\")</code> 的结果（可用 <code>scripts/e2e/range_expect.py</code> 的 <code>expected_encrypt</code> 复算）。",
            ],
            "hint": """<p>想看批量失败时的逐项结构，下一关 L04 会深入；也可以把 <code>raise_on_error=False</code> 加进 batch 观察 <code>BatchOutcome</code> 列表。</p>""",
            "answer": """<pre data-lang="python">from chrome_jsrpc import JsrpcClient
from range_expect import expected_encrypt

pairs = [(f\"item-{i}\", \"key\") for i in range(50)]
with JsrpcClient(\"http://127.0.0.1:8899\", token=\"my-secret\") as client:
    values = client.batch(\"rangeEncrypt\", [[d, k] for d, k in pairs])
assert values == [expected_encrypt(d, k) for d, k in pairs]</pre>""",
        },
        {
            "number": 4,
            "title": "错误的艺术 · 失败隔离与异常",
            "subtitle": "让一个坏苹果不弄坏整筐",
            "difficulty": 2,
            "target": "/login",
            "target_label": "登录页 /login",
            "functions": ["AppCrypto.checkedDiv", "AppCrypto.rejectAsync"],
            "tags": ["PAGE_ERROR", "BatchOutcome", "BatchError", "Promise reject"],
            "mission": """<p>注册 <code>rangeCheckedDiv</code>（path <code>AppCrypto.checkedDiv</code>）与 <code>rangeRejectAsync</code>（path <code>AppCrypto.rejectAsync</code>），观察批量里单项失败如何被隔离，以及 SDK 两种批量返回形态。</p>""",
            "knowledge": [
                "页面函数抛错或 Promise reject → 该项失败 <code>PAGE_ERROR</code>（单条调用映射 HTTP 422）。",
                "<code>batch(..., raise_on_error=False)</code> 返回 <code>list[BatchOutcome]</code>：<code>ok / value / error</code>，可逐项检查。",
                "<code>raise_on_error=True</code>（默认）：任一项失败抛 <code>BatchError</code>，其 <code>.outcomes</code> 是完整结果列表，<code>.function</code> 是函数名。",
            ],
            "steps": [
                "注册 <code>rangeCheckedDiv</code>（模式 <code>http://127.0.0.1/login*</code>，path <code>AppCrypto.checkedDiv</code>）与 <code>rangeRejectAsync</code>（同模式，path <code>AppCrypto.rejectAsync</code>）。",
                """运行示例：<pre data-lang="python">from chrome_jsrpc import BatchError, JsrpcClient, RemoteError

with JsrpcClient(\"http://127.0.0.1:8899\", token=\"my-secret\") as client:
    outcomes = client.batch(\"rangeCheckedDiv\", [[5], [0], [2]], raise_on_error=False)
    print([(o.ok, o.value, o.error) for o in outcomes])

    try:
        client.batch(\"rangeCheckedDiv\", [[5], [0], [2]])
    except BatchError as exc:
        print(\"BatchError:\", exc.function, len(exc.outcomes))

    try:
        client.call(\"rangeRejectAsync\")
    except RemoteError as exc:
        print(exc.code, exc.message)</pre>""",
            ],
            "acceptance": [
                "<code>[[5], [0], [2]]</code> 的 <code>ok</code> 为 <code>[True, False, True]</code>，值分别是 <code>20</code>、错误信息含 <code>zero not allowed</code>、<code>50</code>。",
                "默认 <code>raise_on_error=True</code> 时抛出 <code>BatchError</code>，且 <code>exc.outcomes[1].ok is False</code>。",
                "<code>rejectAsync</code> 单条调用抛 <code>RemoteError</code>，<code>code == \"PAGE_ERROR\"</code> 且信息含 <code>async-boom</code>。",
            ],
            "hint": """<p>批量里的失败项 <code>o.error</code> 是一个 <code>RemoteError</code>，同样有 <code>.code</code> 与 <code>.message</code>；单条调用则直接抛异常。</p>""",
            "answer": """<pre data-lang="python">outcomes = client.batch(\"rangeCheckedDiv\", [[5], [0], [2]], raise_on_error=False)
assert [o.ok for o in outcomes] == [True, False, True]
assert outcomes[0].value == 20 and outcomes[2].value == 50
assert outcomes[1].error.code == \"PAGE_ERROR\"
assert \"zero not allowed\" in outcomes[1].error.message</pre>""",
        },
        {
            "number": 5,
            "title": "值的变形记 · 序列化边界",
            "subtitle": "页面返回值出门前会经过 JSON",
            "difficulty": 2,
            "target": "/login",
            "target_label": "登录页 /login",
            "functions": ["RangeValues.serialize"],
            "tags": ["JSON 序列化", "BigInt", "PAGE_SERIALIZATION"],
            "mission": """<p>注册 <code>rangeSerialize</code>（path <code>RangeValues.serialize</code>），逐个传入 kind，预测并验证返回值经过 chromeJSRPC 后的样子。</p>""",
            "knowledge": [
                "<code>undefined</code>、函数、<code>Symbol</code> → <code>null</code>。",
                "<code>BigInt</code> → 十进制字符串；<code>Date</code> 走 <code>toJSON</code> → ISO 字符串；<code>NaN</code> / <code>Infinity</code> → <code>null</code>。",
                "循环引用无法 JSON 序列化：该项失败 <code>PAGE_SERIALIZATION</code>（HTTP 422），同批其它项不受影响。",
                "可用的 <code>kind</code>：<code>undefined / func / symbol / bigint / mixed / circular / unicode</code>。",
            ],
            "steps": [
                "注册 <code>rangeSerialize</code>：模式 <code>http://127.0.0.1/login*</code>，path <code>RangeValues.serialize</code>。",
                """用 SDK 依次调用各个 kind：<pre data-lang="python">from chrome_jsrpc import JsrpcClient, RemoteError

with JsrpcClient(\"http://127.0.0.1:8899\", token=\"my-secret\") as client:
    for kind in [\"undefined\", \"func\", \"symbol\", \"bigint\", \"mixed\", \"unicode\"]:
        print(kind, \"=>\", client.call(\"rangeSerialize\", kind))
    try:
        client.call(\"rangeSerialize\", \"circular\")
    except RemoteError as exc:
        print(\"circular =>\", exc.code, exc.status_code)</pre>""",
            ],
            "acceptance": [
                "<code>undefined / func / symbol</code> → <code>None</code>；<code>bigint</code> → <code>\"9007199254740993\"</code>；<code>unicode</code> → <code>\"中文-😀-range\"</code>。",
                "<code>mixed</code> → <code>{\"ok\": true, \"big\": \"12345678901234567890\", \"date\": \"2026-01-02T03:04:05.000Z\", \"nan\": None, \"inf\": None}</code>。",
                "<code>circular</code> → <code>RemoteError</code>，<code>code == \"PAGE_SERIALIZATION\"</code>、<code>status_code == 422</code>。",
            ],
            "hint": """<p>这些规则由扩展的页面执行器 <code>pageRunner</code> 的 <code>serializeValue</code> 实现：先替换 BigInt，再 <code>JSON.stringify</code>，抛错则标记为序列化失败。</p>""",
            "answer": """<pre data-lang="python">mixed = client.call(\"rangeSerialize\", \"mixed\")
assert mixed == {
    \"ok\": True,
    \"big\": \"12345678901234567890\",
    \"date\": \"2026-01-02T03:04:05.000Z\",
    \"nan\": None,
    \"inf\": None,
}</pre>""",
        },
    ],
}
