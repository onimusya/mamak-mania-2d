import { execFileSync } from 'node:child_process';
import { cpSync, existsSync, readFileSync, writeFileSync } from 'node:fs';
import { join, resolve } from 'node:path';
import type { Plugin } from 'vite';

/** Git facts for the progress page. They live in build.json, not data.json, because committing them would change them. */
export interface BuildInfo {
  readonly sha: string;
  readonly subject: string;
  readonly date: string;
  readonly dirty: boolean;
  readonly builtAt: string;
  readonly runUrl: string;
  readonly commits: ReadonlyArray<{ readonly sha: string; readonly subject: string; readonly date: string }>;
}

function git(args: string[]): string {
  try {
    return execFileSync('git', args, { stdio: ['ignore', 'pipe', 'ignore'] }).toString().trim();
  } catch {
    return '';
  }
}

export function collectBuildInfo(): BuildInfo {
  const env = process.env;
  const commits = git(['log', '-n', '20', '--format=%H%x1f%aI%x1f%s'])
    .split('\n')
    .filter(Boolean)
    .map((line) => {
      const [sha = '', date = '', subject = ''] = line.split('\x1f');
      return { sha, date, subject: subject.replace(/^\uFEFF/, '') };
    });
  const sha = env['GITHUB_SHA'] ?? commits[0]?.sha ?? 'unknown';
  const own = commits.find((c) => c.sha === sha);
  const runUrl = env['GITHUB_RUN_ID'] && env['GITHUB_REPOSITORY'] ? `${env['GITHUB_SERVER_URL'] ?? 'https://github.com'}/${env['GITHUB_REPOSITORY']}/actions/runs/${env['GITHUB_RUN_ID']}` : '';
  return {
    sha,
    subject: own?.subject ?? '',
    date: own?.date ?? '',
    dirty: !env['GITHUB_SHA'] && git(['status', '--porcelain']) !== '',
    builtAt: new Date().toISOString(),
    runUrl,
    commits,
  };
}

/**
 * Publishes the progress page (AGENTS.md section 7) with the game: copies `progress/` to
 * `dist/progress/` and writes `dist/progress/build.json`. The dev server serves build.json too.
 */
export function progressPlugin(base: string): Plugin {
  let outDir = resolve('dist');
  return {
    name: 'mamak-progress-page',
    configResolved(config) {
      outDir = resolve(config.root, config.build.outDir);
    },
    configureServer(server) {
      server.middlewares.use(`${base}progress/build.json`, (_req, res) => {
        res.setHeader('Content-Type', 'application/json');
        res.end(JSON.stringify(collectBuildInfo()));
      });
    },
    closeBundle() {
      if (process.env['VITEST']) return;
      const source = resolve('progress');
      if (!existsSync(source)) return;
      const target = join(outDir, 'progress');
      cpSync(source, target, { recursive: true });
      const info = collectBuildInfo();
      const page = join(target, 'index.html');
      if (existsSync(page)) writeFileSync(page, readFileSync(page, 'utf8').replaceAll('%COMMIT_SHA%', info.sha));
      writeFileSync(join(target, 'build.json'), JSON.stringify(info, null, 2) + '\n');
    },
  };
}
