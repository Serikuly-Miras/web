// Just the markdown the pages use: a date frontmatter on posts, `#`/`##` headings, paragraphs, `- ` lists, `|` tables, `![]()` image rows and links.

export const escape = (s: string) =>
	s
		.replaceAll('&', '&amp;')
		.replaceAll('<', '&lt;')
		.replaceAll('>', '&gt;')
		.replaceAll('"', '&quot;');

const inline = (s: string) =>
	escape(s).replace(/\[([^\]]+)\]\(([^)\s]+)\)/g, '<a href="$2">$1</a>');

/** Turns `![alt](src)` into HTML; alt arrives unescaped. */
export type Image = (alt: string, src: string) => string;

const imageLine = /^!\[([^\]]*)\]\(([^)\s]+)\)$/;

function block(text: string, image: Image) {
	const heading = text.match(/^(#{1,2}) (.+)$/);
	// The site's top heading is h2, so `#` maps to h2 and `##` to h3.
	if (heading) {
		const tag = `h${heading[1].length + 1}`;
		return `<${tag}>${inline(heading[2])}</${tag}>`;
	}
	const lines = text.split('\n');
	// `| a | b |` rows; the first is the header, the `|---|` row under it is skipped.
	if (lines.every((l) => l.startsWith('|'))) {
		const cells = (l: string) =>
			l
				.replace(/^\||\|$/g, '')
				.split('|')
				.map((c) => inline(c.trim()));
		const [head, , ...body] = lines.map(cells);
		const row = (cs: string[], tag: string) =>
			`<tr>${cs.map((c) => `<${tag}>${c}</${tag}>`).join('')}</tr>`;
		return `<table><thead>${row(head, 'th')}</thead><tbody>${body.map((cs) => row(cs, 'td')).join('')}</tbody></table>`;
	}
	// images on consecutive lines sit side by side in one row
	if (lines.every((l) => imageLine.test(l))) {
		const images = lines.map((l) => {
			const [, alt, src] = l.match(imageLine)!;
			return image(alt, src);
		});
		return `<div class="row">${images.join('')}</div>`;
	}
	if (lines.every((l) => l.startsWith('- '))) {
		return `<ul>${lines.map((l) => `<li>${inline(l.slice(2))}</li>`).join('')}</ul>`;
	}
	return `<p>${inline(lines.join(' '))}</p>`;
}

/** Splits off the optional frontmatter and the leading `# title`, and renders the rest to HTML; `image` decides what an image becomes. */
export function parse(source: string, image: Image) {
	const [, frontmatter, body] = source.match(/^(?:---\n([\s\S]*?)\n---\n)?([\s\S]*)$/)!;
	const meta = Object.fromEntries(
		(frontmatter?.split('\n') ?? []).map((line) => line.split(/:\s*/, 2) as [string, string])
	);
	const [first, ...rest] = body.trim().split(/\n\s*\n/);
	if (!first.startsWith('# ')) throw new Error('page must start with a # title');
	const date: string | undefined = meta.date;
	if (date !== undefined && !/^\d{4}-\d{2}-\d{2}$/.test(date))
		throw new Error('date must be YYYY-MM-DD');
	return { title: first.slice(2), date, html: rest.map((text) => block(text, image)).join('\n') };
}
