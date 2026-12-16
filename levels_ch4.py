CHAPTER = {
    "id": 4,
    "title": "挑战篇",
    "subtitle": "真实世界的难题",
    "summary": "把闭包里的函数挂出来：DevTools 断点挂 this、DOM 调试句柄、2048 位 RSA 与文件批量实战。",
    "tone": "plum",
    "levels": [
        {
            "number": 14,
            "title": "藏起来的函数 · 断点挂载闭包",
            "subtitle": "this.rsaPassword 不在 window 上",
            "difficulty": 4,
            "target": "/vault",
            "target_label": "闭包 RSA 登录页 /vault",
            "functions": ["rsaPassword", "getLoginData"],
            "tags": ["DevTools 断点", "window.__jsrpcTarget", "DOM 调试句柄"],
            "mission": """<p>在 <code>/vault</code> 页面用断点或 DOM 调试句柄把组件闭包挂到 <code>window</code>，再注册 <code>__jsrpcTarget.rsaPassword</code> 并加密一段明文。</p>""",
            "knowledge": [
                "真实页面里的加密逻辑常是 Vue / React 组件方法，依赖 <code>this</code>，并不在 <code>window</code> 全局对象链上；直接注册 <code>rsaPassword</code> 会得到 <code>FUNCTION_NOT_FOUND</code>。",
                "在 DevTools Sources 给 <code>getLoginData</code> 里的 <code>var e = this.rsaPassword(...)</code> 行下断点，暂停时 Console 的 <code>this</code> 是组件实例而不是 <code>window</code>（所以 <code>typeof this.rsaPassword === 'function'</code> 并不代表它是全局的）。",
                "挂载方式：<code>window.__jsrpcTarget = this;</code>，或利用页面 DOM 调试句柄 <code>window.__jsrpcTarget = document.querySelector('#vault-app').__component;</code>。刷新 / 跳转页面后挂载失效，需要重新挂。",
                "<code>rsaPassword(plaintext)</code> 是 2048 位 RSAES-PKCS1-v1_5 加密，使用随机填充，返回 512 位十六进制——同样明文两次调用结果不同。",
            ],
            "steps": [
                "打开 <a href=\"/vault\">/vault</a>。方式一：F12 → Sources → 打开 <code>vault.js</code>，在 <code>getLoginData</code> 的 <code>this.rsaPassword(...)</code> 行下断点，点击页面登录按钮暂停，在 Console 执行 <code>window.__jsrpcTarget = this; window.__jsrpcTarget.rsaPassword.bind(window.__jsrpcTarget);</code> 只需前者；随后恢复运行（F8）。",
                "方式二（更省事）：直接在 Console 执行 <code>window.__jsrpcTarget = document.querySelector('#vault-app').__component;</code>。",
                "在扩展控制台注册 <code>vaultRsa</code>：模式 <code>http://127.0.0.1/vault*</code>，path <code>__jsrpcTarget.rsaPassword</code>。",
                "试跑参数 <code>[\"Vault#2026\"]</code>，或用 SDK 调用两次 <code>client.call(\"vaultRsa\", \"Vault#2026\")</code> 并比较。",
            ],
            "acceptance": [
                "注册并试跑 <code>__jsrpcTarget.rsaPassword</code> 传入 <code>\"Vault#2026\"</code>，得到 512 位小写十六进制字符串（可用正则 <code>^[0-9a-f]{512}$</code> 检查）。",
                "连续两次调用的密文不相同（PKCS#1 v1.5 随机填充）。",
                "能说出为什么暂停 Console 里 <code>this.rsaPassword</code> 是函数，但普通 Console 里 <code>window.rsaPassword</code> 是 <code>undefined</code>。",
            ],
            "hint": """<p>如果不熟悉断点，先在普通 Console 执行 <code>typeof window.rsaPassword</code>（应为 <code>undefined</code>）与 <code>document.querySelector('#vault-app').__component</code> 观察组件对象，再执行挂载。</p>""",
            "answer": """<p>方式一（DOM 调试句柄，Console 里执行）：</p>
<pre data-lang="javascript">window.__jsrpcTarget = document.querySelector('#vault-app').__component;</pre>
<p>方式二（断点）：在 <code>getLoginData</code> 的 <code>this.rsaPassword(...)</code> 行暂停后执行：</p>
<pre data-lang="javascript">window.__jsrpcTarget = this;</pre>
<p>扩展控制台注册（path）：</p>
<pre data-lang="conf">函数名称：vaultRsa
URL 匹配模式：http://127.0.0.1/vault*
调用方式：全局函数路径
页面函数路径：__jsrpcTarget.rsaPassword</pre>
<p>SDK 调用并验证随机填充：</p>
<pre data-lang="python">import re
c1 = client.call("vaultRsa", "Vault#2026")
c2 = client.call("vaultRsa", "Vault#2026")
assert re.fullmatch(r"[0-9a-f]{512}", c1)
assert c1 != c2</pre>""",
        },
        {
            "number": 15,
            "title": "终极关 · RSA 登录与文件批量实战",
            "subtitle": "闭包、RSA、后端解密与批量脚本的合奏",
            "difficulty": 5,
            "target": "/vault",
            "target_label": "闭包 RSA 登录页 /vault",
            "functions": ["submitLogin", "rsaPassword"],
            "tags": ["RSA 后端解密", "/api/vault/login", "多行文本文件"],
            "mission": """<p>完成闭包内登录函数调用，再写一个「逐行读取文本文件批量加密」的脚本，核对后端记录与输出对齐。</p>""",
            "knowledge": [
                "<code>submitLogin()</code> 调用 <code>getLoginData()</code>（<code>this.rsaPassword(this.passwordNode.value())</code>）并 POST <code>/api/vault/login</code>；Flask 用测试专用私钥解密 PKCS#1 v1.5 密文，校验 <code>vault-user / Vault#2026</code> 后记录到 <code>vaultLogins</code>。",
                "密文是随机的，校验应看长度 / 字符集与后端解密结果，而不是固定值。",
                "批量处理文件：一行一个明文，按 <code>chunk_size</code> 分批 <code>client.batch(func, [[v] for v in chunk], raise_on_error=False)</code>；输出按输入顺序每行一个结果，失败行写 <code>ERROR &lt;code&gt;: &lt;message&gt;</code> 保持行号对齐，空行跳过。",
            ],
            "steps": [
                "确保已完成 L14 的挂载（<code>window.__jsrpcTarget</code> 仍有效；若刷新过页面需重新挂载）。",
                "注册 <code>vaultLogin</code>：模式 <code>http://127.0.0.1/vault*</code>，path <code>__jsrpcTarget.submitLogin</code>；调用 <code>client.call(\"vaultLogin\")</code>。",
                "写一个逐行读取文本文件的脚本（参考 <code>doc/usage/sdk.md</code> 的「多行文本文件」示例或 <code>tmp/try_rsa_file.py</code>）：准备 3 行明文文件，<code>--chunk-size 2</code> 运行，检查输出文件每行结果。",
                "查看后端记录 <code>curl http://127.0.0.1:8787/api/records</code>，确认 <code>vaultLogins</code> 里有成功与失败记录（失败记录可把错误密文 POST 到 <code>/api/vault/login</code> 观察 401）。",
            ],
            "acceptance": [
                "<code>vaultLogin()</code> 返回 <code>{status: 200, ok: true, user: \"vault-user\"}</code>。",
                "输出文件行数等于输入文件的有效行数（跳过空行），每行成功结果匹配 <code>^[0-9a-f]{512}$</code>，且顺序与输入一致。",
                "<code>/api/records</code> 的 <code>vaultLogins</code> 包含 <code>vault-user</code> 的成功记录；用错误密文直接 POST <code>/api/vault/login</code> 会得到 401 <code>BAD_CREDENTIALS</code> 并追加一条失败记录。",
                "故意在文件中放一个会让页面函数出错的输入（或制造一次整批级错误如关闭标签页）时，脚本能给出明确错误或 <code>ERROR</code> 行而不破坏其余输出对齐。",
            ],
            "hint": """<p>参考脚本 <code>tmp/try_rsa_file.py</code>（若已删除，按 <code>doc/usage/sdk.md</code> 的示例重建）。字段含义：<code>--func rsaPassword</code> 是注册名，不是页面路径。</p>""",
            "answer": """<pre data-lang="python"># 1) 闭包登录
login = client.call("vaultLogin")
assert login == {"status": 200, "ok": True, "user": "vault-user"}

# 2) 逐行批量加密文件（核心逻辑）
from pathlib import Path
import json, re

def run_file(input_path: str, out_path: str | None = None, function: str = "vaultRsa", chunk_size: int = 50):
    lines = [l for l in Path(input_path).read_text(encoding="utf-8-sig").splitlines() if l.strip()]
    out = Path(out_path or input_path + ".out")
    outputs, failed = [], 0
    for start in range(0, len(lines), chunk_size):
        chunk = lines[start:start + chunk_size]
        outcomes = client.batch(function, [[v] for v in chunk], raise_on_error=False)
        for outcome in outcomes:
            if outcome.ok:
                value = outcome.value
                outputs.append(value if isinstance(value, str) else json.dumps(value, ensure_ascii=False))
            else:
                failed += 1
                outputs.append(f"ERROR {outcome.error.code}: {outcome.error.message}")
    out.write_text("\\n".join(outputs) + "\\n", encoding="utf-8")
    return outputs, failed

outputs, failed = run_file("tmp/l15-inputs.txt", chunk_size=2)
assert failed == 0 and len(outputs) == 3
assert all(re.fullmatch(r"[0-9a-f]{512}", line) for line in outputs)

# 3) 错误密文验证后端 401 与记录
import httpx
wrong = outputs[0][:-1] + ("0" if outputs[0][-1] != "0" else "1")
res = httpx.post("http://127.0.0.1:8787/api/vault/login",
                 json={"username": "vault-user", "cipher": wrong})
assert res.status_code == 401 and res.json()["error"]["code"] == "BAD_CREDENTIALS"</pre>""",
        },
    ],
}
