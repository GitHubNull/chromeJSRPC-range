(function () {
  var RULES = {
    python: [
      ['comment', /#[^\n]*/y],
      [
        'string',
        /(?:[rRbBuUfF]{0,2})(?:'''[\s\S]*?'''|"""[\s\S]*?"""|'(?:\\.|[^'\\\n])*'|"(?:\\.|[^"\\\n])*")/y,
      ],
      ['number', /\b(?:0[xX][0-9a-fA-F]+|\d+(?:\.\d+)?)\b/y],
      [
        'keyword',
        /\b(?:from|import|as|def|class|return|if|elif|else|for|while|in|not|and|or|is|None|True|False|with|try|except|finally|raise|pass|break|continue|lambda|assert|async|await|yield|global|nonlocal)\b/y,
      ],
      [
        'builtin',
        /\b(?:print|len|range|str|int|list|dict|set|tuple|isinstance|open|type|enumerate|zip|sorted|any|all|re)\b/y,
      ],
      ['function', /\b[A-Za-z_][\w]*(?=\s*\()/y],
      ['operator', /(?:==|!=|<=|>=|\/\/|\*\*|->|[+\-*\/%=<>!&|^~])/y],
      ['punct', /[(){}\[\],.:;]/y],
    ],
    javascript: [
      ['comment', /\/\/[^\n]*|\/\*[\s\S]*?\*\//y],
      ['string', /'(?:\\.|[^'\\\n])*'|"(?:\\.|[^"\\\n])*"|`(?:\\.|[^`\\])*`/y],
      [
        'keyword',
        /\b(?:async|await|function|return|const|let|var|if|else|for|while|of|in|new|typeof|instanceof|throw|try|catch|finally|class|extends|import|export|default|this|null|undefined|true|false)\b/y,
      ],
      ['number', /\b(?:0[xX][0-9a-fA-F]+|\d+(?:\.\d+)?)\b/y],
      [
        'builtin',
        /\b(?:window|document|console|navigator|Promise|Object|Array|JSON|String|Number|Boolean|BigInt)\b/y,
      ],
      ['function', /\b[A-Za-z_$][\w$]*(?=\s*\()/y],
      ['operator', /(?:===|!==|==|!=|=>|<=|>=|\?\?|\.\.\.|[+\-*\/%=<>!&|^~?:])/y],
      ['punct', /[(){}\[\],.;]/y],
    ],
    json: [
      ['key', /"(?:\\.|[^"\\])*"(?=\s*:)/y],
      ['string', /"(?:\\.|[^"\\])*"/y],
      ['number', /-?\b\d+(?:\.\d+)?(?:[eE][+-]?\d+)?\b/y],
      ['keyword', /\b(?:true|false|null)\b/y],
      ['punct', /[{}\[\],:]/y],
    ],
    conf: [
      ['comment', /#[^\n]*/y],
      ['key', /[A-Za-z\u4e00-\u9fa5][\w\u4e00-\u9fa5 -]*(?=：)/y],
      ['value', /(?:https?|wss?):\/\/[^\s]+/y],
      ['string', /"(?:\\.|[^"\\\n])*"|'(?:\\.|[^'\\\n])*'/y],
      ['number', /\b\d+(?:\.\d+)?\b/y],
    ],
    bash: [
      ['comment', /#[^\n]*/y],
      ['string', /'(?:[^']*)'|"(?:\\.|[^"\\\n])*"/y],
      ['variable', /\$\w+|\$\{[^}]+\}/y],
      ['keyword', /\b(?:uv|run|python3?|node|curl|echo|export|cd|npm|pnpm|cargo|git)\b/y],
      ['flag', /--?[A-Za-z][\w-]*/y],
      ['number', /\b\d+\b/y],
      ['operator', /[|&;<>]/y],
    ],
    html: [
      ['comment', /<!--[\s\S]*?-->/y],
      ['string', /"(?:[^"]*)"|'(?:[^']*)'/y],
      ['tag', /<\/?[A-Za-z][\w-]*|\/?>/y],
      ['attr', /\b[A-Za-z-]+(?==)/y],
      ['punct', /=/y],
    ],
    text: [],
  };

  var LABELS = {
    python: 'Python',
    javascript: 'JavaScript',
    json: 'JSON',
    conf: '配置',
    bash: 'Shell',
    html: 'HTML',
    text: '文本',
  };

  function esc(text) {
    return text.replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;');
  }

  function normalizeLang(lang) {
    var key = String(lang || '').toLowerCase();
    if (key === 'js') return 'javascript';
    if (key === 'sh' || key === 'shell') return 'bash';
    if (key === 'plain' || key === 'plaintext' || key === '') return 'text';
    return RULES[key] ? key : 'text';
  }

  function label(lang) {
    return LABELS[normalizeLang(lang)] || '文本';
  }

  function highlight(code, lang) {
    var rules = RULES[normalizeLang(lang)] || [];
    if (!rules.length) return esc(code);
    var out = '';
    var plain = '';
    var i = 0;
    function flush() {
      if (plain) {
        out += esc(plain);
        plain = '';
      }
    }
    while (i < code.length) {
      var matched = false;
      for (var r = 0; r < rules.length; r += 1) {
        var re = rules[r][1];
        re.lastIndex = i;
        var m = re.exec(code);
        if (m && m.index === i && m[0].length > 0) {
          flush();
          out += '<span class="hl-' + rules[r][0] + '">' + esc(m[0]) + '</span>';
          i += m[0].length;
          matched = true;
          break;
        }
      }
      if (!matched) {
        plain += code.charAt(i);
        i += 1;
      }
    }
    flush();
    return out;
  }

  function detectLang(code) {
    var trimmed = String(code || '').trim();
    if (!trimmed) return 'text';
    if (/(?:^|\n)\s*(?:from\s+[\w.]+\s+import|import\s+[A-Za-z_]|def\s+\w+\(|async\s+def\s|print\(|assert\s)/.test(trimmed)) {
      return 'python';
    }
    if (/(?:^|\n)\s*(?:\/\/|const |let |var |function |async function|window\.|document\.)/.test(trimmed)) {
      return 'javascript';
    }
    if (/^[\[{][\s\S]*[\]}]$/.test(trimmed)) {
      try {
        JSON.parse(trimmed);
        return 'json';
      } catch (err) {
        /* 不是 JSON */
      }
    }
    if (/(?:^|\n)\s*(?:\$ |uv run |curl |node |python3? |cd |git )/.test(trimmed)) return 'bash';
    if (/[\u4e00-\u9fa5A-Za-z][^：\n]*：/.test(trimmed)) return 'conf';
    return 'text';
  }

  window.RangeCode = {
    highlight: highlight,
    detectLang: detectLang,
    normalizeLang: normalizeLang,
    label: label,
  };
})();
