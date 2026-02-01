const esbuild = require('esbuild');
const path = require('path');

const watch = process.argv.includes('--watch');

const commonConfig = {
  bundle: true,
  minify: false,
  sourcemap: true,
  target: ['chrome90'],
};

async function build() {
  // Background service worker
  await esbuild.build({
    ...commonConfig,
    entryPoints: ['src/background/index.ts'],
    outfile: 'dist/background.js',
    format: 'esm',
  });

  // Content scripts
  await esbuild.build({
    ...commonConfig,
    entryPoints: ['src/content/twitter.ts', 'src/content/linkedin.ts'],
    outdir: 'dist/content',
    format: 'iife',
  });

  console.log('Build complete!');
}

if (watch) {
  // Watch mode
  Promise.all([
    esbuild.context({
      ...commonConfig,
      entryPoints: ['src/background/index.ts'],
      outfile: 'dist/background.js',
      format: 'esm',
    }).then(ctx => ctx.watch()),
    esbuild.context({
      ...commonConfig,
      entryPoints: ['src/content/twitter.ts', 'src/content/linkedin.ts'],
      outdir: 'dist/content',
      format: 'iife',
    }).then(ctx => ctx.watch()),
  ]).then(() => {
    console.log('Watching for changes...');
  });
} else {
  build().catch(() => process.exit(1));
}
