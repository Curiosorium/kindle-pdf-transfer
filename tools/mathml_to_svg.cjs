#!/usr/bin/env node
// Convert a JSON array of MathML snippets into standalone SVG using MathJax v3.
const { mathjax } = require('mathjax-full/js/mathjax.js');
const { MathML } = require('mathjax-full/js/input/mathml.js');
const { SVG } = require('mathjax-full/js/output/svg.js');
const { liteAdaptor } = require('mathjax-full/js/adaptors/liteAdaptor.js');
const { RegisterHTMLHandler } = require('mathjax-full/js/handlers/html.js');

let input = '';
process.stdin.setEncoding('utf8');
process.stdin.on('data', chunk => input += chunk);
process.stdin.on('end', () => {
  try {
    const items = JSON.parse(input);
    const adaptor = liteAdaptor();
    RegisterHTMLHandler(adaptor);
    const document = mathjax.document('', {
      InputJax: new MathML(),
      OutputJax: new SVG({ fontCache: 'none' })
    });
    const output = items.map(item => {
      const node = document.convert(item.mathml, { display: Boolean(item.display) });
      const html = adaptor.outerHTML(node);
      const start = html.indexOf('<svg');
      const end = html.indexOf('</svg>', start);
      if (start < 0 || end < 0) throw new Error('MathJax did not return SVG markup');
      return html.slice(start, end + '</svg>'.length);
    });
    process.stdout.write(JSON.stringify(output));
  } catch (error) {
    process.stderr.write(String(error.stack || error));
    process.exitCode = 1;
  }
});
