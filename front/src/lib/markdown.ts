// Just the markdown the pages use: a date frontmatter on posts, `#`/`##` headings, paragraphs, `- ` lists and links.

const escape = (s: string) =>
	s
		.replaceAll('&', '&amp;')
		.replaceAll('<', '&lt;')
		.replaceAll('>', '&gt;')
		.replaceAll('"', '&quot;');

const inline = (s: string) =>
	escape(s).replace(/\[([^\]]+)\]\(([^)\s]+)\)/g, '<a href="$2">$1</a>');

function block(text: string) {
	const heading = text.match(/^(#{1,2}) (.+)$/);
	// The site's top heading is h2, so `#` maps to h2 and `##` to h3.
	if (heading) {
		const tag = `h${heading[1].length + 1}`;
		return `<${tag}>${inline(heading[2])}</${tag}>`;
	}
	const lines = text.split('\n');
	if (lines.every((l) => l.startsWith('- '))) {
		return `<ul>${lines.map((l) => `<li>${inline(l.slice(2))}</li>`).join('')}</ul>`;
	}
	return `<p>${inline(lines.join(' '))}</p>`;
}

/** Renders markdown without frontmatter. */
export const render = (source: string) =>
	source
		.trim()
		.split(/\n\s*\n/)
		.map(block)
		.join('\n');

/** For posts: splits off the frontmatter and the leading `# title`, and renders the rest to HTML. */
export function parse(source: string) {
	const match = source.match(/^---\n([\s\S]*?)\n---\n([\s\S]*)$/);
	if (!match) throw new Error('post is missing its --- frontmatter ---');
	const meta = Object.fromEntries(
		match[1].split('\n').map((line) => line.split(/:\s*/, 2) as [string, string])
	);
	const [first, ...rest] = match[2].trim().split(/\n\s*\n/);
	if (!first.startsWith('# ')) throw new Error('post must start with a # title');
	if (!/^\d{4}-\d{2}-\d{2}$/.test(meta.date ?? '')) throw new Error('post needs date: YYYY-MM-DD');
	return { title: first.slice(2), date: meta.date as string, html: rest.map(block).join('\n') };
}
