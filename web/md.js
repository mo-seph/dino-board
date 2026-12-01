// A small Markdown reader for the documents on this site: headings, paragraphs, lists, tables, code,
// bold, italic and links. renderMarkdown(text, link) returns HTML; link(href) may rewrite a link's address.
function renderMarkdown(text, link) {
  const esc = s => s.replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;");
  function inline(s) {
    const code = [];                          // set `code` aside first, so that **bold with `code` in it** works
    s = s.replace(/`([^`]*)`/g, (m, c) => "\u0000" + (code.push(c) - 1) + "\u0000");
    return esc(s)
      .replace(/\[([^\]]+)\]\(([^)\s]+)\)/g, (m, label, href) => '<a href="' + (link ? link(href) : href) + '">' + label + "</a>")
      .replace(/\*\*([^*]+)\*\*/g, "<b>$1</b>")
      .replace(/(^|[\s(])\*([^*\s][^*]*)\*(?=[\s.,;:)!?]|$)/g, "$1<i>$2</i>")
      .replace(/\u0000(\d+)\u0000/g, (m, n) => "<code>" + esc(code[+n]) + "</code>");
  }
  const cells = row => {                      // split a table row on |, but not inside `code`
    const out = [""];
    let code = false;
    for (const ch of row.trim().replace(/^\|/, "").replace(/\|$/, "")) {
      if (ch === "`") code = !code;
      if (ch === "|" && !code) out.push(""); else out[out.length - 1] += ch;
    }
    return out.map(c => c.trim());
  };
  const lines = text.replace(/\r/g, "").split("\n");
  const html = [];
  let i = 0;
  const blank = l => l === undefined || /^\s*$/.test(l);
  const item = /^\s{0,3}([-*]|\d+\.)\s+/;
  while (i < lines.length) {
    const l = lines[i];
    if (blank(l)) { i++; continue; }
    if (/^```/.test(l)) {
      const code = [];
      for (i++; i < lines.length && !/^```/.test(lines[i]); i++) code.push(lines[i]);
      i++;
      html.push("<pre>" + esc(code.join("\n")) + "</pre>");
    } else if (/^#{1,4}\s/.test(l)) {
      const n = l.match(/^#+/)[0].length;
      html.push("<h" + n + ">" + inline(l.replace(/^#+\s+/, "")) + "</h" + n + ">");
      i++;
    } else if (/^\|/.test(l) && /^\|[\s:|-]+\|?\s*$/.test(lines[i + 1] || "")) {
      const rows = ["<tr>" + cells(l).map(c => "<th>" + inline(c) + "</th>").join("") + "</tr>"];
      for (i += 2; i < lines.length && /^\|/.test(lines[i]); i++)
        rows.push("<tr>" + cells(lines[i]).map(c => "<td>" + inline(c) + "</td>").join("") + "</tr>");
      html.push('<div class="card wide"><table>' + rows.join("") + "</table></div>");
    } else if (item.test(l)) {
      const tag = /^\s*\d/.test(l) ? "ol" : "ul";
      const items = [];
      while (i < lines.length && !blank(lines[i]) && (item.test(lines[i]) || /^\s+\S/.test(lines[i]))) {
        if (item.test(lines[i])) items.push(lines[i].replace(item, "")); else items[items.length - 1] += " " + lines[i].trim();
        i++;
      }
      html.push("<" + tag + ">" + items.map(t => "<li>" + inline(t) + "</li>").join("") + "</" + tag + ">");
    } else {
      const para = [];
      while (i < lines.length && !blank(lines[i]) && !/^(```|#{1,4}\s|\|)/.test(lines[i]) && !item.test(lines[i])) para.push(lines[i++].trim());
      html.push("<p>" + inline(para.join(" ")) + "</p>");
    }
  }
  return html.join("\n");
}
if (typeof module !== "undefined") module.exports = renderMarkdown;
