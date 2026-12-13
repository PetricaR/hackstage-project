/**
 * Renders a DeckSpec JSON with the app's own exporter (src/web/src/deck-export):
 *   <out>.pptx  editable PowerPoint, from buildPptx (the exporter the product ships)
 *   <out>.html  every slide laid out by layoutSlide, the same frames as the PowerPoint, for Chrome to print to PDF
 *
 * One addition lives here and not in the product: a "screenshot" layout (title, framed image, numbered callouts).
 * The product code is not changed: a screenshot slide is laid out as a title-only "points" slide and the image is added on top.
 *
 * Usage (from the repo root): see presentation/build/build.sh
 */
import { readFileSync, writeFileSync } from 'node:fs';
import { dirname, extname, resolve } from 'node:path';
import JSZip from 'jszip';
import type { DeckSpec, Slide } from '../../src/web/src/deck-export/deck';
import { SLIDE_H, SLIDE_W, formatChartValue, layoutSlide, themeOf, type El, type SlideFrame, type TextEl } from '../../src/web/src/deck-export/deckLayout';
import { buildPptx } from '../../src/web/src/deck-export/pptx';

type Shot = Slide & { layout: 'screenshot'; image: string };
type InSlide = Slide | Shot;

/** Layout labels the product writes in Romanian, shown in English in this deck. */
const LABELS: Record<string, string> = { 'DE REȚINUT': 'KEY POINTS', 'PAȘII URMĂTORI': 'NEXT STEPS' };

const [, , input, out] = process.argv;
if (!input || !out) throw new Error('usage: render <deck.json> <out-stem>');
const base = dirname(resolve(input));
const raw = JSON.parse(readFileSync(input, 'utf8')) as Omit<DeckSpec, 'slides'> & { slides: InSlide[] };

const isShot = (s: InSlide): s is Shot => (s.layout as string) === 'screenshot';
// The product sees a plain deck: screenshot slides become title-only points slides.
const deck: DeckSpec = { ...raw, slides: raw.slides.map((s) => (isShot(s) ? { ...s, layout: 'points', points: [], takeaways: undefined } : s)) as Slide[] };
const theme = themeOf(deck);

// ── screenshot geometry ────────────────────────────────────────────────────
const IMG_BOX = { x: 0.6, y: 2.05, w: 8.55, h: 4.75 };
const PANEL = { x: 9.45, y: 2.05, w: SLIDE_W - 0.6 - 9.45, h: 4.75 };

function pngSize(buf: Buffer): { w: number; h: number } {
  if (buf.readUInt32BE(0) === 0x89504e47) return { w: buf.readUInt32BE(16), h: buf.readUInt32BE(20) };
  // JPEG: walk the segments to the SOF marker
  let i = 2;
  while (i < buf.length) {
    const marker = buf.readUInt16BE(i);
    const len = buf.readUInt16BE(i + 2);
    if (marker >= 0xffc0 && marker <= 0xffc3) return { w: buf.readUInt16BE(i + 7), h: buf.readUInt16BE(i + 5) };
    i += 2 + len;
  }
  throw new Error('unknown image format');
}

function image(s: Shot) {
  const file = resolve(base, s.image);
  const buf = readFileSync(file);
  const { w, h } = pngSize(buf);
  const scale = Math.min(IMG_BOX.w / w, IMG_BOX.h / h);
  const iw = w * scale;
  const ih = h * scale;
  const mime = extname(file).toLowerCase() === '.png' ? 'image/png' : 'image/jpeg';
  return { data: `data:${mime};base64,${buf.toString('base64')}`, x: IMG_BOX.x + (IMG_BOX.w - iw) / 2, y: IMG_BOX.y, w: iw, h: ih };
}

// ── PowerPoint ─────────────────────────────────────────────────────────────
async function pptx() {
  const pres = buildPptx(deck);
  // pptxgenjs keeps the slides it built, in order; the screenshot and its callouts go on top of the title-only slide.
  const slides = (pres as unknown as { _slides: { addImage: (o: object) => void; addShape: (t: string, o: object) => void; addText: (t: unknown, o: object) => void }[] })._slides;
  raw.slides.forEach((s, i) => {
    if (!isShot(s)) return;
    const img = image(s);
    const sl = slides[i];
    sl.addShape(pres.ShapeType.roundRect, { x: img.x - 0.06, y: img.y - 0.06, w: img.w + 0.12, h: img.h + 0.12, fill: { color: theme.soft }, line: { color: theme.rule, width: 0.75 }, rectRadius: 0.08, objectName: 'Screenshot frame' });
    sl.addImage({ data: img.data, x: img.x, y: img.y, w: img.w, h: img.h, objectName: 'Screenshot', altText: s.title });
    (s.takeaways ?? []).slice(0, 4).forEach((tk, k) => {
      const y = PANEL.y + 0.1 + k * 1.2;
      sl.addShape(pres.ShapeType.ellipse, { x: PANEL.x, y, w: 0.42, h: 0.42, fill: { color: theme.primary }, objectName: `Callout ${k + 1} circle` });
      sl.addText(String(k + 1), { x: PANEL.x, y, w: 0.42, h: 0.42, fontSize: 13, bold: true, color: 'FFFFFF', align: 'center', valign: 'middle', margin: 0, fontFace: theme.bodyFont });
      sl.addText(tk, { x: PANEL.x + 0.6, y: y - 0.04, w: PANEL.w - 0.6, h: 1.05, fontSize: 15, color: theme.ink, valign: 'top', margin: 0, fontFace: theme.bodyFont, objectName: `Callout ${k + 1}` });
    });
  });
  const bytes = (await pres.write({ outputType: 'nodebuffer' })) as Buffer;
  // English labels for the two headings the layout writes in Romanian.
  const zip = await JSZip.loadAsync(bytes);
  for (const name of Object.keys(zip.files).filter((n) => /^ppt\/slides\/slide\d+\.xml$/.test(n))) {
    let xml = await zip.file(name)!.async('string');
    for (const [ro, en] of Object.entries(LABELS)) xml = xml.split(ro).join(en);
    zip.file(name, xml);
  }
  writeFileSync(`${out}.pptx`, await zip.generateAsync({ type: 'nodebuffer', compression: 'DEFLATE' }));
}

// ── HTML (for the PDF) ─────────────────────────────────────────────────────
const esc = (s: string) => s.replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;');
const inch = (v: number) => `${(v * 96).toFixed(2)}px`;
const box = (e: { x: number; y: number; w: number; h: number }) => `left:${inch(e.x)};top:${inch(e.y)};width:${inch(e.w)};height:${inch(e.h)};`;
const font = (f: 'head' | 'body') => (f === 'head' ? theme.headFont : theme.bodyFont);

function text(e: TextEl): string {
  const just = { top: 'flex-start', middle: 'center', bottom: 'flex-end' }[e.valign ?? 'top'];
  const paras = e.paras.map((p) => {
    const runs = p.runs.map((r) => {
      const t = LABELS[r.text] ?? r.text;
      const st = [r.bold ? 'font-weight:700' : '', r.italic ? 'font-style:italic' : '', r.color ? `color:#${r.color}` : '', r.size ? `font-size:${r.size}pt` : ''].filter(Boolean).join(';');
      return st ? `<span style="${st}">${esc(t)}</span>` : esc(t);
    }).join('');
    return `<p style="margin:0 0 ${e.paraSpaceAfter ?? 0}pt">${p.bullet ? '• ' : ''}${runs}</p>`;
  }).join('');
  return `<div class="t" style="${box(e)}font-family:${font(e.font)};font-size:${e.size}pt;color:#${e.color};font-weight:${e.bold ? 700 : 400};text-align:${e.align ?? 'left'};justify-content:${just};line-height:${(1.2 * (e.lineSpacing ?? 1)).toFixed(3)};letter-spacing:${e.charSpacing ? `${e.charSpacing}pt` : 'normal'}">${paras}</div>`;
}

function donut(e: Extract<El, { kind: 'chart' }>): string {
  const c = e.chart;
  const vals = c.series[0]?.values ?? [];
  const total = vals.reduce((a, b) => a + b, 0) || 1;
  const W = e.w * 96;
  const H = e.h * 96;
  const r = Math.min(H * 0.44, W * 0.27);
  const cx = r + 30;
  const cy = H / 2;
  const hole = 0.62;
  let a0 = -Math.PI / 2;
  const arcs: string[] = [];
  const labels: string[] = [];
  vals.forEach((v, i) => {
    const a1 = a0 + (v / total) * 2 * Math.PI;
    const big = a1 - a0 > Math.PI ? 1 : 0;
    const p = (a: number, rr: number) => `${(cx + rr * Math.cos(a)).toFixed(2)},${(cy + rr * Math.sin(a)).toFixed(2)}`;
    arcs.push(`<path d="M${p(a0, r)} A${r},${r} 0 ${big} 1 ${p(a1, r)} L${p(a1, r * hole)} A${r * hole},${r * hole} 0 ${big} 0 ${p(a0, r * hole)} Z" fill="#${e.colors[i]}"/>`);
    const am = (a0 + a1) / 2;
    const [lx, ly] = p(am, r * (1 + hole) / 2).split(',');
    labels.push(`<text x="${lx}" y="${ly}" dy="0.35em" text-anchor="middle" font-size="16" font-weight="700" fill="#fff">${Math.round((v / total) * 100)}%</text>`);
    a0 = a1;
  });
  const lx = cx + r + 40;
  const legend = c.categories.map((cat, i) => {
    const y = cy - (c.categories.length * 34) / 2 + i * 34 + 17;
    return `<rect x="${lx}" y="${y - 8}" width="16" height="16" rx="3" fill="#${e.colors[i]}"/><text x="${lx + 26}" y="${y}" dy="0.35em" font-size="17" fill="#${theme.ink}">${esc(cat)}</text>`;
  }).join('');
  return `<svg style="position:absolute;${box(e)}" viewBox="0 0 ${W} ${H}" font-family="${theme.bodyFont}">${arcs.join('')}${labels.join('')}${legend}</svg>`;
}

function bars(e: Extract<El, { kind: 'chart' }>): string {
  const c = e.chart;
  const vals = c.series[0]?.values ?? [];
  const max = Math.max(...vals, 1);
  const W = e.w * 96;
  const H = e.h * 96;
  const n = vals.length;
  const labelW = W * 0.32;
  const rowH = H / n;
  return `<svg style="position:absolute;${box(e)}" viewBox="0 0 ${W} ${H}" font-family="${theme.bodyFont}">${vals.map((v, i) => {
    const y = i * rowH + rowH * 0.2;
    const bw = ((W - labelW - 90) * v) / max;
    const col = e.perPoint ? e.colors[i] : e.colors[0];
    return `<text x="${labelW - 10}" y="${y + rowH * 0.3}" dy="0.35em" text-anchor="end" font-size="14" fill="#${theme.muted}">${esc(c.categories[i])}</text><rect x="${labelW}" y="${y}" width="${bw}" height="${rowH * 0.6}" fill="#${col}"/><text x="${labelW + bw + 8}" y="${y + rowH * 0.3}" dy="0.35em" font-size="14" fill="#${theme.ink}">${esc(formatChartValue(v, c))}</text>`;
  }).join('')}</svg>`;
}

function el(e: El): string {
  switch (e.kind) {
    case 'text':
      return text(e);
    case 'shape': {
      const op = e.transparency ? (1 - e.transparency / 100).toFixed(2) : '1';
      const border = e.line ? `border:${e.lineWidth ?? 1}pt solid #${e.line};` : '';
      if (e.shape === 'chevron') {
        return `<svg style="position:absolute;${box(e)}" viewBox="0 0 100 100" preserveAspectRatio="none"><polygon points="0,0 55,0 100,50 55,100 0,100 45,50" fill="#${e.fill}" opacity="${op}"/></svg>`;
      }
      const radius = e.shape === 'ellipse' ? '50%' : e.shape === 'roundRect' ? inch(e.radius ?? 0.1) : '0';
      return `<div class="s" style="${box(e)}background:${e.fill ? `#${e.fill}` : 'transparent'};opacity:${op};border-radius:${radius};${border}"></div>`;
    }
    case 'chart':
      return e.chart.type === 'donut' ? donut(e) : bars(e);
    case 'table': {
      const head = e.columns.map((c, i) => `<th style="width:${inch(e.colW[i])};text-align:${e.numeric[i] ? 'right' : 'left'}">${esc(c)}</th>`).join('');
      const body = e.rows.map((r, ri) => `<tr style="background:${ri % 2 ? `#${theme.soft}` : '#fff'}">${e.columns.map((_, i) => `<td style="text-align:${e.numeric[i] ? 'right' : 'left'}${i === e.columns.length - 1 ? `;font-weight:700;color:#${theme.primary}` : ''}">${esc(r[i] ?? '')}</td>`).join('')}</tr>`).join('');
      return `<table style="position:absolute;left:${inch(e.x)};top:${inch(e.y)};width:${inch(e.w)};font-size:${e.size}pt;--rh:${inch(e.rowH)}"><thead><tr>${head}</tr></thead><tbody>${body}</tbody></table>`;
    }
  }
}

function shotHtml(s: Shot): string {
  const img = image(s);
  const frame = `<div class="s" style="${box({ x: img.x - 0.06, y: img.y - 0.06, w: img.w + 0.12, h: img.h + 0.12 })}background:#${theme.soft};border:0.75pt solid #${theme.rule};border-radius:${inch(0.08)}"></div>`;
  const pic = `<img src="${img.data}" style="position:absolute;${box(img)}"/>`;
  const callouts = (s.takeaways ?? []).slice(0, 4).map((tk, k) => {
    const y = PANEL.y + 0.1 + k * 1.2;
    return `<div class="s" style="${box({ x: PANEL.x, y, w: 0.42, h: 0.42 })}background:#${theme.primary};border-radius:50%;color:#fff;font:700 13pt ${theme.bodyFont};display:flex;align-items:center;justify-content:center">${k + 1}</div>`
      + `<div class="t" style="${box({ x: PANEL.x + 0.6, y: y - 0.04, w: PANEL.w - 0.6, h: 1.05 })}font:15pt/1.25 ${theme.bodyFont};color:#${theme.ink}">${esc(tk)}</div>`;
  }).join('');
  return frame + pic + callouts;
}

function slideHtml(i: number): string {
  const f: SlideFrame = layoutSlide(deck, i);
  const s = raw.slides[i];
  const num = f.number ? `<div class="t" style="${box(f.number)}font:${f.number.size}pt ${theme.bodyFont};color:#${f.number.color};text-align:right;justify-content:center">${f.number.value}</div>` : '';
  return `<section style="background:#${f.background}">${f.elements.map(el).join('')}${isShot(s) ? shotHtml(s) : ''}${num}</section>`;
}

function html(): string {
  const css = `@page{size:${SLIDE_W}in ${SLIDE_H}in;margin:0}*{box-sizing:border-box}html,body{margin:0;padding:0}
section{position:relative;width:${SLIDE_W}in;height:${SLIDE_H}in;overflow:hidden;page-break-after:always;break-after:page}
section:last-child{page-break-after:auto;break-after:auto}
.t{position:absolute;display:flex;flex-direction:column;overflow:hidden;white-space:normal;overflow-wrap:break-word}
.s{position:absolute}
table{border-collapse:collapse;font-family:${theme.bodyFont};color:#${theme.ink};table-layout:fixed}
th{background:#${theme.dark};color:#fff;font-weight:700;height:var(--rh);padding:0 8px}
td{height:var(--rh);padding:0 8px;border-bottom:0.75pt solid #${theme.rule}}
img{object-fit:contain}`;
  return `<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><title>${esc(deck.title)}</title><style>${css}</style></head><body>${deck.slides.map((_, i) => slideHtml(i)).join('')}</body></html>`;
}

await pptx();
writeFileSync(`${out}.html`, html());
console.log(`wrote ${out}.pptx and ${out}.html (${deck.slides.length} slides)`);
