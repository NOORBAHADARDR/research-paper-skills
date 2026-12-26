#!/usr/bin/env node
// Render a self-contained vector figure at a requested print width.
'use strict';
const fs = require('node:fs/promises');
const path = require('node:path');
const sharp = require('sharp');

async function main() {
  const [input, output, millimetres, resolution, minType, ...extra] = process.argv.slice(2);
  const width = Number(millimetres);
  const ppi = Number(resolution);
  if (extra.length || (minType !== undefined && !(Number(minType)>0 && Number.isFinite(Number(minType))))
      || !input || !output || !/\.svg$/i.test(input) || !/\.(png|tif|tiff)$/i.test(output)
      || !(width > 0 && Number.isFinite(width)) || !Number.isInteger(ppi) || ppi < 1 || ppi > 100000) {
    throw new Error('Usage: node export_svg.cjs source.svg output.png|output.tiff width_mm ppi [minimum_type_pt]');
  }
  const pixels = Math.ceil(width * ppi / 25.4);
  const bytes = await fs.readFile(input);
  const markup = bytes.toString('utf8');
  if (/<(?:\w+:)?(?:image|script|foreignObject)\b|<!DOCTYPE|@import|(?:href\s*=\s*["']|url\(\s*["']?)(?!#)/i.test(markup)) {
    throw new Error('Use self-contained vector artwork without external links, active content, or raster images.');
  }
  const head = (markup.match(/<svg\b[^>]*>/i)||[''])[0];
  const box = (head.match(/\bviewBox=["']([^"']+)["']/i)||[])[1]?.trim().split(/[ ,]+/).map(Number);
  const labels = markup.match(/<text\b[^>]*>/gi)||[];
  const spans = markup.match(/<tspan\b[^>]*>/gi)||[];
  const supported = spans.every(t => /^<tspan data-script="(base|sub|super)" dy="-?\d+\.\d+" font-size="\d+\.\d+"(?: font-style="italic")?>$/.test(t));
  const simple = labels.length && box?.[2]>0 && supported && !/<style\b|\btransform\s*=|\sstyle\s*=/i.test(markup);
  const sizes = labels.map(t => Number((t.match(/\bfont-size=["']([.\d]+)["']/)||[])[1]));
  const known = simple && sizes.every(x => Number.isFinite(x) && x>0);
  const typePt = known ? sizes.reduce((a,b)=>Math.min(a,b),Infinity)*width*72/(box[2]*25.4) : null;
  const scriptSizes = known ? spans.filter(t=>!t.includes('data-script="base"')).map(t=>Number(t.match(/font-size="([.\d]+)"/)[1])) : [];
  const scriptPt = scriptSizes.length ? scriptSizes.reduce((a,b)=>Math.min(a,b),Infinity)*width*72/(box[2]*25.4) : null;
  if (minType && !labels.length) {
    throw new Error('No live text found to measure. Inspect outlined text at print size before exporting without a text threshold.');
  }
  const hint = Number((head.match(/data-min-pt=["']([.\d]+)["']/)||[])[1]);
  const floor = Number(minType) || (hint>0 ? Math.min(hint,8) : 8);
  const interval = head.includes('data-plot="interval"') || markup.includes('id="estimate-1"');
  if (scriptPt !== null && scriptPt + 0.001 < floor) {
    if (minType) throw new Error('Smallest script would be '+scriptPt.toFixed(2)+' pt, below '+floor+' pt. Enlarge or recompose the label.');
    console.error('Inspect subscript or superscript legibility at '+scriptPt.toFixed(2)+' pt. Check the journal minimum.');
  }
  if (typePt !== null && typePt + 0.001 < floor) {
    throw new Error('Smallest type would be '+typePt.toFixed(2)+' pt, below '+floor+' pt. '+
      (interval ? 'Rebuild the interval SVG with --width-mm '+width+' and --font-pt '+floor+'.' :
      'Recompose for this width or supply a verified venue minimum as the final argument.'));
  }
  if (labels.length && typePt===null) {
    if (minType) throw new Error('Cannot verify type for complex SVG text. Inspect the rendered size manually.');
    console.error('Type size unverified for complex SVG. Inspect the printed labels.');
  }
  const meta = await sharp(bytes, {density: 72}).metadata();
  if (meta.format !== 'svg' || !meta.width || !meta.height) throw new Error('Provide an SVG with explicit dimensions.');
  // Measure the renderer. Physical-unit and pixel SVGs scale differently across versions.
  let density = 72;
  const measure = async d => (await sharp(bytes, {density:d}).metadata()).width;
  let current = meta.width;
  let below = 0;
  while (current < pixels) {
    if (density >= 100000) throw new Error('Set physical dimensions on the SVG before export.');
    below = density;
    density = Math.min(100000, Math.max(density+1,
      Math.ceil(density * Math.min(1.5, Math.sqrt(pixels/current)))));
    current = await measure(density);
  }
  while (density - below > 1) {
    const mid = Math.floor((density + below)/2);
    if (await measure(mid) < pixels) below = mid;
    else density = mid;
  }
  const renderer = sharp(bytes, {density}).resize({width: pixels, withoutEnlargement:true})
    .flatten({background:'white'}).toColourspace('srgb').withMetadata({density:ppi});
  const tiff = /\.tiff?$/i.test(output);
  const data = await (tiff ? renderer.tiff({compression:'lzw'}) : renderer.png()).toBuffer();
  const result = await sharp(data).metadata();
  if (result.width !== pixels || Math.abs(result.density-ppi) > 1 || !result.density) {
    throw new Error('Output width or resolution did not match the request. Check SVG dimensions.');
  }
  // Compare at actual raster size, allowing for pixel rounding. A mismatched
  // viewport normally adds margins, but preserveAspectRatio="none" warps it.
  if (box?.length === 4 && box[2] > 0 && box[3] > 0) {
    const expected = result.width * box[3] / box[2];
    if (Math.abs(result.height - expected) > Math.max(1, expected * .01)) {
      if (/\bpreserveAspectRatio\s*=\s*["']\s*(?:defer\s+)?none\b/i.test(head)) {
        throw new Error('The SVG stretches the viewBox to a different aspect ratio. Recompose the source or restore uniform scaling.');
      }
      console.error('The exported frame differs from the SVG viewBox. Inspect margins, cropping and printed type size.');
    }
  }
  await fs.writeFile(output, data);
  console.log(JSON.stringify({file:path.basename(output), width:result.width, height:result.height,
    intendedWidthMm:width, ppi:result.density, effectivePpi:result.width*25.4/width,
    smallestSimpleTypePt:typePt, ...(scriptPt!==null ? {smallestScriptPt:scriptPt} : {}), inspectLabels:true}));
}
main().catch(e => { console.error(e.message); process.exitCode=1; });
