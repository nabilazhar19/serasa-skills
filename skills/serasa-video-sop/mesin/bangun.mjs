import { build } from 'esbuild';
await build({ entryPoints: ['src/index.js'], bundle: true, format: 'iife', globalName: 'SVS', outfile: 'keluar/mesin.js', minify: process.argv.includes('--rapat'), target: 'chrome110', legalComments: 'none', logLevel: 'info' });
