CHAPTER = {
    "id": 2,
    "title": "进阶篇",
    "subtitle": "理解扩展与页面机制",
    "summary": "expression 与 Promise、超时语义、严格 CSP、多标签页选择与 iframe 边界。",
    "tone": "amber",
    "levels": [
        {
            "number": 6,
            "title": "表达式与 Promise",
            "subtitle": "当页面只给你一段代码",
            "difficulty": 2,
            "target": "/login",
            "target_label": "登录页 /login",
            "functions": ["AppCrypto.encodeAsync"],
            "tags": ["expression 模式", "async / await", "this 差异"],
            "mission": """<p>用「JS 函数表达式」注册异步函数 <code>encodeAsync</code>，对比 path 与 expression 两种模式的差异。</p>""",
            "knowledge": [
                "expression 模式在页面内执行 <code>new Function('return (' + code + ')')()</code> 得到函数；要求目标页 CSP 允许 <code>unsafe-eval</code>。",
                "表达式不会绑定 <code>this</code>（调用时 <code>this = undefined</code>）；要访问全局对象请显式写 <code>window.AppCrypto.encodeAsync(data)</code>。",
                "页面函数返回 Promise 时扩展会 <code>await</code>，直到 resolve 或 reject。",
            ],
            "steps": [
                "在扩展控制台新增注册：函数名称 <code>rangeEncryptAsync</code>，URL 匹配模式 <code>http://127.0.0.1/login*</code>，调用方式选「JS 函数表达式」，表达式填 <code>async (data) =&gt; window.AppCrypto.encodeAsync(data)</code>。",
                "试跑参数 <code>[\"世界-ok\"]</code>；再用 SDK 调用 <code>client.call(\"rangeEncryptAsync\", \"世界-ok\")</code>。",
            ],
            "acceptance": [
                "试跑与 SDK 调用都返回 <code>\"async:5LiW55WMLW9r\"</code>。",
                "能说明 path 与 expression 的差异：是否依赖 eval、是否保留 <code>this</code> 绑定、各自适用的页面 CSP。",
            ],
            "hint": """<p>本页没有 CSP 响应头，允许 <code>new Function</code>；到了 L08 的严格 CSP 页，同一个表达式就会被拒绝。</p>""",
            "answer": """<pre data-lang="conf">函数名称：rangeEncryptAsync
URL 匹配模式：http://127.0.0.1/login*
调用方式：JS 函数表达式
表达式：async (data) => window.AppCrypto.encodeAsync(data)
试跑参数：["世界-ok"]
预期结果："async:5LiW55WMLW9r"</pre>""",
        },
        {
            "number": 7,
            "title": "时间与耐心 · 超时语义",
            "subtitle": "超时不是取消，只是不再等待",
            "difficulty": 2,
            "target": "/login",
            "target_label": "登录页 /login",
            "functions": ["AppCrypto.delay"],
            "tags": ["timeout_ms", "TIMEOUT / 504"],
            "mission": """<p>注册 <code>rangeDelay</code>（path <code>AppCrypto.delay</code>），用较小的 <code>timeout_ms</code> 触发超时，再验证后续调用正常。</p>""",
            "knowledge": [
                "扩展侧有 <code>withTimeout</code>，relay 侧也有 <code>timeout_ms</code> 等待计时；两边超时都映射为 <code>TIMEOUT</code>（HTTP 504）。",
                "<code>timeout_ms</code> 默认 30s，会被夹在 <code>[100, 600000]</code> 范围内。",
                "超时后扩展只是放弃等待；页面里的 Promise 仍会继续跑完——不要用同步死循环测试，否则会阻塞整个页面。",
            ],
            "steps": [
                "注册 <code>rangeDelay</code>：模式 <code>http://127.0.0.1/login*</code>，path <code>AppCrypto.delay</code>。",
                """运行示例：<pre data-lang="python">from chrome_jsrpc import JsrpcClient, RemoteError

with JsrpcClient(\"http://127.0.0.1:8899\", token=\"my-secret\") as client:
    try:
        client.call(\"rangeDelay\", 1500, \"late\", timeout_ms=300)
    except RemoteError as exc:
        print(exc.code, exc.status_code)
    print(client.call(\"rangeEncrypt\", \"after-timeout\", \"k\"))</pre>""",
            ],
            "acceptance": [
                "<code>delay(1500, \"late\", timeout_ms=300)</code> 抛 <code>RemoteError</code>，<code>code == \"TIMEOUT\"</code>、<code>status_code == 504</code>。",
                "紧接着再调用 <code>rangeEncrypt</code> 仍然成功，页面没有被卡死。",
            ],
            "hint": """<p><code>timeout_ms</code> 是 <code>call</code> 的具名参数：<code>client.call(func, *args, timeout_ms=300)</code>；不传则使用 relay 默认 30s。</p>""",
            "answer": """<pre data-lang="python">try:
    client.call(\"rangeDelay\", 1500, \"late\", timeout_ms=300)
    raise AssertionError(\"expected Timeout\")
except RemoteError as exc:
    assert exc.code == \"TIMEOUT\" and exc.status_code == 504
assert client.call(\"rangeEncrypt\", \"after-timeout\", \"k\") == expected_encrypt(\"after-timeout\", \"k\")</pre>""",
        },
        {
            "number": 8,
            "title": "铜墙铁壁 · 严格 CSP",
            "subtitle": "path 不用 eval，expression 可能被拒",
            "difficulty": 3,
            "target": "/strict",
            "target_label": "严格 CSP 页 /strict",
            "functions": ["StrictCrypto.tag", "(a, b) => a + b"],
            "tags": ["CSP", "unsafe-eval", "INVALID_CODE"],
            "mission": """<p>在严格 CSP 页 <code>/strict</code> 同时注册 path 与 expression 两个函数，比较结果并解释原因。</p>""",
            "knowledge": [
                "<code>/strict</code> 响应头 <code>Content-Security-Policy</code> 的 <code>script-src 'self'</code> 不含 <code>unsafe-eval</code>。",
                "path 模式只按点分路径取值、不调用 <code>eval</code> / <code>new Function</code>，严格 CSP 页面可用；expression 需要 <code>new Function</code>，被 CSP 拦截后返回 <code>INVALID_CODE</code>（422）。",
                "页面上的 <code>StrictCrypto.evalBlocked</code> 记录页面脚本尝试 <code>new Function</code> 是否被拦截，可用于确认环境。",
            ],
            "steps": [
                "打开 <a href=\"/strict\">/strict</a> 标签页。",
                "注册 <code>strictTag</code>：模式 <code>http://127.0.0.1/strict</code>，path <code>StrictCrypto.tag</code>。",
                "再注册 <code>strictExpr</code>：同模式，expression 填 <code>(a, b) =&gt; a + b</code>。",
                "分别用 SDK 调用 <code>client.call(\"strictTag\", \"csp-ok\")</code> 与 <code>client.call(\"strictExpr\", 2, 3)</code>。",
            ],
            "acceptance": [
                "<code>strictTag(\"csp-ok\")</code> 返回 <code>\"strict:OSkqdzUxJi47PQ==\"</code>。",
                "<code>strictExpr(2, 3)</code> 抛 <code>RemoteError</code>，<code>code == \"INVALID_CODE\"</code>、<code>status_code == 422</code>。",
            ],
            "hint": """<p>URL 模式写成 <code>http://127.0.0.1/login*</code> 会选不到 <code>/strict</code> 标签页并报 <code>NO_MATCHING_TAB</code>；两种函数请在 <code>/strict</code> 上都试一次。</p>""",
            "answer": """<p>先注册两条（配置）：</p>
<pre data-lang="conf">函数名称：strictTag
调用方式：全局函数路径
页面函数路径：StrictCrypto.tag
URL 匹配模式：http://127.0.0.1/strict

函数名称：strictExpr
调用方式：JS 函数表达式
表达式：(a, b) =&gt; a + b
URL 匹配模式：http://127.0.0.1/strict</pre>
<p>再调用验证：</p>
<pre data-lang="python">assert client.call("strictTag", "csp-ok") == "strict:OSkqdzUxJi47PQ=="
try:
    client.call("strictExpr", 2, 3)
    raise AssertionError("expected INVALID_CODE")
except RemoteError as exc:
    assert exc.code == "INVALID_CODE" and exc.status_code == 422</pre>""",
        },
        {
            "number": 9,
            "title": "找对标签页 · URL 模式与多标签",
            "subtitle": "URL 模式匹配的是标签页，不是接口域名",
            "difficulty": 3,
            "target": "/tabs-active",
            "target_label": "标签页识别页 /tabs-active 与 /tabs-order",
            "functions": ["RangeTabs.identify"],
            "tags": ["URL 匹配模式", "active 优先", "lastAccessed", "tab_id"],
            "mission": """<p>多开 <code>/tabs-active?slot=red|blue</code> 与 <code>/tabs-order?slot=green|yellow</code>，注册两条函数，验证标签页选择规则与 <code>tab_id</code> 覆盖。</p>""",
            "knowledge": [
                "扩展按注册项的 URL 模式过滤 <code>chrome.tabs.query({})</code> 返回的 <code>tab.url</code>（当前标签页地址），与页面函数请求的接口域名无关；端口不写进模式。",
                "多个标签页匹配时：先选活动标签页（<code>active</code>），否则选 <code>lastAccessed</code> 最近的标签页。",
                "调用时传 <code>tab_id</code> 可精确指定目标；标签页不存在 → <code>TAB_NOT_FOUND</code>（404）；没有标签页匹配模式 → <code>NO_MATCHING_TAB</code>（409）。",
            ],
            "steps": [
                "打开 4 个标签页：<code>/tabs-active?slot=red</code>、<code>/tabs-active?slot=blue</code>、<code>/tabs-order?slot=green</code>、<code>/tabs-order?slot=yellow</code>。",
                "注册 <code>tabActive</code>（path <code>RangeTabs.identify</code>，模式 <code>http://127.0.0.1/tabs-active*</code>）与 <code>tabOrder</code>（同 path，模式 <code>http://127.0.0.1/tabs-order*</code>）。",
                "让红色页成为活动标签页，用 SDK 调用 <code>tabActive()</code>；再通过 <code>tab_id</code> 指定蓝色页（tab id 可在扩展控制台页面的 DevTools 里执行 <code>chrome.tabs.query({})</code> 查看）。",
                "让绿色、黄色页都不是活动标签页，且先访问绿色再访问黄色，再调用 <code>tabOrder()</code>。",
            ],
            "acceptance": [
                "红色页活动时 <code>tabActive()</code> → <code>\"tab:red\"</code>；传蓝色页 <code>tab_id</code> → <code>\"tab:blue\"</code>。",
                "绿色、黄色页都非活动且黄页更新更晚时，<code>tabOrder()</code> → <code>\"tab:yellow\"</code>。",
                "传一个不存在的 <code>tab_id</code> → <code>RemoteError</code>，<code>code == \"TAB_NOT_FOUND\"</code>（404）。",
            ],
            "hint": """<p>把注册模式误写成某个接口域名（例如 <code>http://api.example.com/*</code>）会直接得到 <code>NO_MATCHING_TAB</code>，因为扩展匹配的是标签页 URL。</p>""",
            "answer": """<pre data-lang="python">assert client.call("tabActive") == "tab:red"
assert client.call("tabActive", tab_id=blue_tab_id) == "tab:blue"
assert client.call("tabOrder") == "tab:yellow"
try:
    client.call("tabActive", tab_id=999_999_999)
except RemoteError as exc:
    assert exc.code == "TAB_NOT_FOUND" and exc.status_code == 404</pre>""",
        },
        {
            "number": 10,
            "title": "看得见与看不见 · iframe 边界",
            "subtitle": "扩展只走进主 frame",
            "difficulty": 3,
            "target": "/frame",
            "target_label": "iframe 限制页 /frame",
            "functions": ["RangeFrame.where", "RangeFrame.childOnly"],
            "tags": ["iframe 限制", "主 frame 注入"],
            "mission": """<p>注册 <code>frameWhere</code>（path <code>RangeFrame.where</code>）与 <code>frameChildOnly</code>（path <code>RangeFrame.childOnly</code>），解释为何一个成功、一个 <code>FUNCTION_NOT_FOUND</code>。</p>""",
            "knowledge": [
                "<code>chrome.scripting.executeScript({target: {tabId}, ...})</code> 默认只向目标页<strong>主 frame</strong>注入执行器。",
                "path 模式在顶层 <code>globalThis</code> 按点分路径查找；iframe 子 frame 里的函数不在顶层对象链上。",
                "已知限制：暂不支持调用 iframe 内函数；只有主 frame 全局可达的函数才能按顶层路径注册。",
            ],
            "steps": [
                "打开 <a href=\"/frame\">/frame</a>，观察 iframe 子页里显示了 <code>where: child</code> 与 <code>childOnly: child-only</code>。",
                "注册 <code>frameWhere</code> 与 <code>frameChildOnly</code>：模式均为 <code>http://127.0.0.1/frame</code>，path 分别为 <code>RangeFrame.where</code>、<code>RangeFrame.childOnly</code>。",
                "用 SDK 分别调用两个函数。",
            ],
            "acceptance": [
                "<code>frameWhere()</code> → <code>\"top\"</code>（命中的是顶层函数）。",
                "<code>frameChildOnly()</code> → <code>RemoteError</code>，<code>code == \"FUNCTION_NOT_FOUND\"</code>（404）。",
                "能说明子 frame 里的 <code>childOnly</code> 虽然真实存在，但为什么顶层路径取不到。",
            ],
            "hint": """<p>在页面 Console 里执行 <code>typeof RangeFrame.childOnly</code>（顶层）与 <code>document.querySelector('iframe').contentWindow.RangeFrame.childOnly</code> 可以对比两边的差异。</p>""",
            "answer": """<pre data-lang="python">assert client.call("frameWhere") == "top"
try:
    client.call("frameChildOnly")
    raise AssertionError("expected FUNCTION_NOT_FOUND")
except RemoteError as exc:
    assert exc.code == "FUNCTION_NOT_FOUND" and exc.status_code == 404</pre>""",
        },
    ],
}
