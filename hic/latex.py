"""LaTeX -> plain text for the open grammar (langsci/517): headings, tables and glossed examples survive."""
from __future__ import annotations

import re
import unicodedata

ACC = {"^": "\u0302", "'": "\u0301", "`": "\u0300", "v": "\u030c", '"': "\u0308", "=": "\u0304", "~": "\u0303",
       "d": "\u0323", "c": "\u0327", "b": "\u0331", "u": "\u0306", ".": "\u0307", "H": "\u030b", "r": "\u030a"}
DROP_ARG = r"(?:is|il|ia|label|vspace|hspace|vspace\*|hspace\*|TabPositions|pagestyle|includegraphics|input|setcounter|" \
           r"addtocounter|renewcommand|definecolor|lohead|rehead|todo|mycomment|noindent)"
SYM = {r"\O": "Ø", r"\emptyset": "Ø", r"\ae": "æ", r"\o": "ø", r"\i": "i", r"\j": "j", r"\textgreater": ">",
       r"\textless": "<", r"\rightarrow": "→", r"\to": "→", r"\ldots": "…", r"\dots": "…", r"\textasciitilde": "~",
       r"\textbackslash": "\\", r"\&": "&", r"\%": "%", r"\_": "_", r"\#": "#", r"\$": "$", r"\S": "§",
       r"\textquotesingle": "'", r"\textbar": "|", r"\quad": " ", r"\qquad": " ", r"\leftarrow": "←",
       r"\textrightarrow": "→", r"\sim": "~", r"\approx": "≈", r"\neq": "≠", r"\,": " ", r"\;": " ", r"\ ": " "}


def _braced(s: str, i: int) -> tuple[str, int]:
    """s[i] == '{' -> (inner text, index after the closing brace)"""
    d, j = 0, i
    while j < len(s):
        c = s[j]
        if c == "\\":
            j += 2
            continue
        d += (c == "{") - (c == "}")
        j += 1
        if d == 0:
            return s[i + 1 : j - 1], j
    return s[i + 1 :], len(s)


def args_of(s: str, i: int, n: int) -> tuple[list[str], int]:
    out = []
    while len(out) < n:
        while i < len(s) and s[i] in " \n\t%":
            if s[i] == "%":
                i = s.find("\n", i)
                if i < 0:
                    return out, len(s)
            i += 1
        if i >= len(s) or s[i] != "{":
            break
        a, i = _braced(s, i)
        out.append(a)
    return out, i


def _sub_cmd(s: str, name: str, n: int, fn) -> str:
    pat = re.compile(r"\\" + name + r"(?![A-Za-z])\*?(?:\[[^\]]*\])*\s*(?=\{)")
    out, i = [], 0
    while True:
        m = pat.search(s, i)
        if not m:
            return "".join(out) + s[i:]
        a, j = args_of(s, m.end(), n)
        if len(a) < n:
            out.append(s[i : m.end()])
            i = m.end()
            continue
        out.append(s[i : m.start()] + fn(*a))
        i = j


def _accents(s: str) -> str:
    s = re.sub(r"\\stackunder(?:\[[^\]]*\])?\{\\\^\{?\\?([a-z])\}?\}\{\\'\{\}\}", lambda m: m[1] + "\u0302\u0301", s)
    s = re.sub(r"\\E(?![A-Za-z])(\{\})?", "e\u0302\u0301", s)
    for _ in range(3):
        s = re.sub(r"\\([\^'`\"=~.])\s*\{?\\?([A-Za-zæɛøəɨɑŋʃ])\}?", lambda m: m[2] + ACC[m[1]], s)
        s = re.sub(r"\\([vdcbuHr])\s*\{\\?([^{}\\])(-?)\}", lambda m: m[2] + ACC[m[1]] + m[3], s)
    return s


def inline(s: str) -> str:
    s = re.sub(r"(?<!\\)%.*", "", s)
    s = _accents(s)
    for c in ("is", "il", "ia", "label", "vspace", "hspace", "TabPositions", "phantomsection", "todo", "mycomment",
              "addlines", "largerpage", "enlargethispage", "cmidrule", "cline", "color", "centering"):
        s = _sub_cmd(s, c, 1, lambda a: "")
    s = _sub_cmd(s, "footnote", 1, lambda a: f" [note: {a}]")
    s = _sub_cmd(s, "footnotetext", 1, lambda a: f" [note: {a}]")
    s = _sub_cmd(s, "textsc", 1, lambda a: a.upper() if re.fullmatch(r"[\w\s.:/\-=()∅;,+>]*", a) else a)
    s = _sub_cmd(s, "multirow", 3, lambda a, b, c: c)
    s = _sub_cmd(s, "multicolumn", 3, lambda a, b, c: c)
    s = _sub_cmd(s, "resizebox", 3, lambda a, b, c: c)
    s = _sub_cmd(s, "href", 2, lambda a, b: b)
    s = _sub_cmd(s, "textcolor", 2, lambda a, b: b)
    s = _sub_cmd(s, "stackunder", 2, lambda a, b: a)
    s = re.sub(r"\\(?:text|paren|alt|auto|foot)?cite[a-z]*\*?(?:\[([^\]]*)\])?(?:\[[^\]]*\])?\{([^}]*)\}",
               lambda m: f"({m[2].replace('_', ' ')}{': ' + m[1] if m[1] else ''})", s)
    s = re.sub(r"\\(?:auto|c|page|name|eq)?ref\{([^}]*)\}", r"<\1>", s)
    s = re.sub(r"\\(?:item)\s*(?:\[([^\]]*)\])?", lambda m: f"\n- {m[1] + ' ' if m[1] else ''}", s)
    s = re.sub(r"\\(?:begin|end)\{[^}]*\}(?:\[[^\]]*\])?", "", s)
    for k, v in sorted(SYM.items(), key=lambda kv: -len(kv[0])):
        s = re.sub(re.escape(k) + (r"(?![A-Za-z])" if k[-1].isalpha() else ""), lambda m: v, s)
    s = re.sub(r"\\\\(\[[^\]]*\])?\*?", "\n", s)
    s = re.sub(r"\\tab(?![A-Za-z])", " | ", s)
    for _ in range(6):  # any other one-argument formatting command keeps its argument
        s2 = re.sub(r"\\[A-Za-z]+\*?(?:\[[^\]]*\])?\{([^{}]*)\}", r"\1", s)
        if s2 == s:
            break
        s = s2
    s = re.sub(r"\\[A-Za-z]+\*?(?:\[[^\]]*\])?", "", s)
    s = s.replace("{", "").replace("}", "").replace("$", "").replace("``", '"').replace("''", '"').replace("~", " ")
    s = s.replace("---", "—").replace("--", "–").replace("`", "‘").replace("\\", "")
    return unicodedata.normalize("NFC", s)


def table(s: str) -> str:
    cap = []
    s = _sub_cmd(s, "caption", 1, lambda a: cap.append(a) or "")
    body = re.sub(r"\\begin\{(tabular[x*]?|tabularx|longtable)\}(\[[^\]]*\])?(\{[^{}]*(\{[^{}]*\}[^{}]*)*\})+", "", s)
    body = re.sub(r"(?<!\\)%.*", "", body)
    rows = []
    for r in re.split(r"\\\\(?:\[[^\]]*\])?", body):
        r = re.sub(r"\\(hline|toprule|midrule|bottomrule|lsptoprule|lspbottomrule|tablevspace)(?![a-z])", "", r)
        cells = [re.sub(r"\s+", " ", inline(c)).strip() for c in re.split(r"(?<!\\)&", r)]
        if any(cells):
            rows.append("| " + " | ".join(cells) + " |")
    head = f"TABLE: {re.sub(r'\\s+', ' ', inline(cap[0])).strip()}\n" if cap else "TABLE:\n"
    return "\n" + head + "\n".join(rows) + "\n"


def examples(s: str) -> str:
    """\\gll/\\glt blocks -> three labelled lines."""

    def one(m):
        lines = re.split(r"\\\\(?:\[[^\]]*\])?", m[2])
        lines = [re.sub(r"\s+", " ", inline(x)).strip() for x in lines]
        lines = [x for x in lines if x]
        return "\n  " + "\n  ".join(lines) + "\n  " + re.sub(r"\s+", " ", inline(m[3])).strip() + "\n"

    return re.sub(r"\\(gll|glll)\s+(.*?)\\(?:glt|trans)\s+(.*?)(?=\\z|\\ex|\\ea|\\end|\n\s*\n)", one, s, flags=re.S)


def to_text(tex: str) -> str:
    tex = re.sub(r"(?<!\\)%.*", "", tex)
    tex = re.sub(r"\\begin\{figure\}.*?\\end\{figure\}", "", tex, flags=re.S)
    tex = re.sub(r"\\begin\{(table\*?|sidewaystable|longtable)\}(\[[^\]]*\])?(.*?)\\end\{\1\}", lambda m: table(m[0]),
                 tex, flags=re.S)
    tex = examples(tex)
    tex = re.sub(r"\\(ea|ex|z)(?![A-Za-z])", lambda m: "\n(ex) " if m[1] != "z" else "\n", tex)
    t = inline(tex)
    t = re.sub(r"[ \t]+", " ", t)
    t = re.sub(r" *\n *", "\n", t)
    t = re.sub(r"\(ex\)\s*\(ex\)", "(ex)", t)
    return re.sub(r"\n{2,}", "\n", t).strip()


SEC = re.compile(r"\\(chapter|section|subsection|subsubsection|paragraph|phonemesubsubsubsection)\*?(?:\[[^\]]*\])?(?=\{)")


def sections(tex: str, chapter_no: int) -> list[dict]:
    """Split a chapter into numbered sections, computing the numbers LaTeX would print."""
    tex = re.sub(r"(?<!\\)%.*", "", tex)
    marks = []
    for m in SEC.finditer(tex):
        a, j = _braced(tex, m.end())
        marks.append((m.start(), j, m[1], a))
    out, c = [], [0, 0, 0]
    for k, (s0, s1, kind, title) in enumerate(marks):
        end = marks[k + 1][0] if k + 1 < len(marks) else len(tex)
        if kind == "chapter":
            num = str(chapter_no)
        elif kind == "section":
            c = [c[0] + 1, 0, 0]
            num = f"{chapter_no}.{c[0]}"
        elif kind == "subsection":
            c = [c[0], c[1] + 1, 0]
            num = f"{chapter_no}.{c[0]}.{c[1]}"
        elif kind == "subsubsection":
            c = [c[0], c[1], c[2] + 1]
            num = f"{chapter_no}.{c[0]}.{c[1]}.{c[2]}"
        else:
            num = ""
        raw = tex[s0:end]
        out.append({"num": num, "title": re.sub(r"\s+", " ", inline(title)).strip(),
                    "text": to_text(tex[s1:end]), "labels": re.findall(r"\\label\{([^}]*)\}", raw)})
    merged = []
    for s in out:  # unnumbered paragraphs join the section above them
        if s["num"] or not merged:
            merged.append(s)
        else:
            merged[-1]["text"] += f"\n{s['title']}: {s['text']}"
            merged[-1]["labels"] += s["labels"]
    return merged
