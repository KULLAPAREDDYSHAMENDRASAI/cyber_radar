import { spawn, spawnSync, type ChildProcess } from 'child_process';
import express from 'express';
import fs from 'fs';
import { createProxyMiddleware } from 'http-proxy-middleware';
import path from 'path';
import { fileURLToPath } from 'url';

const __filename = fileURLToPath(import.meta.url);
const __dirname = path.dirname(__filename);

const PORT = Number(process.env.PORT || 3000);
const FASTAPI_PORT = Number(process.env.FASTAPI_PORT || 8081);
const FASTAPI_TARGET = `http://127.0.0.1:${FASTAPI_PORT}`;

function resolvePythonExecutable(): string {
  const venvPython = path.join(__dirname, '.venv', 'bin', 'python');
  if (fs.existsSync(venvPython)) {
    return venvPython;
  }
  return 'python3';
}

function hasFastApiInstalled(pythonBin: string): boolean {
  const check = spawnSync(pythonBin, ['-c', 'import fastapi, uvicorn, sqlalchemy, apscheduler, httpx'], {
    cwd: __dirname,
    stdio: 'ignore',
  });
  return check.status === 0;
}

function ensurePythonEnvironment(): string {
  let pythonBin = resolvePythonExecutable();
  if (hasFastApiInstalled(pythonBin)) {
    return pythonBin;
  }

  console.log('Bootstrapping Python virtual environment for Cyber Event Radar backend...');
  const bootstrapCmd = [
    'export PATH="$HOME/.local/bin:/tmp:$PATH"',
    'if ! command -v uv >/dev/null 2>&1; then curl -LsSf https://astral.sh/uv/install.sh | sh; fi',
    'uv venv .venv --python python3',
    'uv pip install --python .venv/bin/python -r backend/requirements.txt',
  ].join(' && ');

  const res = spawnSync('bash', ['-lc', bootstrapCmd], {
    cwd: __dirname,
    stdio: 'inherit',
  });
  if (res.status !== 0) {
    console.error('Failed to bootstrap Python backend environment.');
  }
  pythonBin = resolvePythonExecutable();
  return pythonBin;
}

function startFastApiBackend(pythonBin: string, onUnexpectedExit?: () => void): ChildProcess {
  const child = spawn(
    pythonBin,
    ['-m', 'uvicorn', 'backend.app.main:app', '--host', '127.0.0.1', '--port', String(FASTAPI_PORT)],
    {
      cwd: __dirname,
      env: { ...process.env, PYTHONPATH: __dirname },
      stdio: 'inherit',
    }
  );
  child.on('exit', (code, signal) => {
    if (code !== null && code !== 0) {
      console.error(`FastAPI backend exited with code ${code} (signal ${signal})`);
      onUnexpectedExit?.();
    }
  });
  return child;
}

async function waitForFastApi(maxWaitMs = 30000): Promise<void> {
  const started = Date.now();
  while (Date.now() - started < maxWaitMs) {
    try {
      const resp = await fetch(`${FASTAPI_TARGET}/health`);
      if (resp.ok) {
        const data = (await resp.json()) as { service?: string };
        if (data?.service === 'Cyber Event Radar') {
          return;
        }
      }
    } catch {
      // retry
    }
    await new Promise((r) => setTimeout(r, 250));
  }
  console.warn('FastAPI health check timed out during startup; proxy will retry on incoming requests.');
}

async function main() {
  const pythonBin = ensurePythonEnvironment();
  let shuttingDown = false;
  let backendProc: ChildProcess;

  const launchBackend = () => {
    backendProc = startFastApiBackend(pythonBin, () => {
      if (!shuttingDown) {
        console.log('Restarting FastAPI backend in 1s...');
        setTimeout(() => {
          if (!shuttingDown) {
            launchBackend();
          }
        }, 1000);
      }
    });
  };
  launchBackend();

  const cleanup = () => {
    shuttingDown = true;
    if (backendProc && !backendProc.killed) {
      backendProc.kill('SIGTERM');
    }
    process.exit(0);
  };
  process.on('SIGINT', cleanup);
  process.on('SIGTERM', cleanup);

  await waitForFastApi();

  const app = express();

  app.use(
    createProxyMiddleware({
      target: FASTAPI_TARGET,
      changeOrigin: false,
      pathFilter: ['/api', '/health', '/docs', '/openapi.json'],
      proxyTimeout: 180000,
      timeout: 180000,
      on: {
        error: (err, _req, res) => {
          console.error('FastAPI proxy error:', err.message);
          if ('writeHead' in res && !res.headersSent) {
            res.writeHead(500, { 'Content-Type': 'application/json' });
            res.end(
              JSON.stringify({
                detail: `Backend service temporarily unavailable (${err.message}). Please retry in a moment.`,
              })
            );
          }
        },
      },
    })
  );

  if (process.env.NODE_ENV === 'production') {
    const distDir = path.join(__dirname, 'dist');
    app.use(express.static(distDir));
    app.get('*', (_req, res) => {
      res.sendFile(path.join(distDir, 'index.html'));
    });
  } else {
    const { createServer: createViteServer } = await import('vite');
    const vite = await createViteServer({
      server: { middlewareMode: true },
      appType: 'spa',
    });
    app.use(vite.middlewares);
  }

  app.listen(PORT, '0.0.0.0', () => {
    console.log(`Cyber Event Radar server listening on http://0.0.0.0:${PORT}`);
  });
}

main().catch((err) => {
  console.error('Failed to start Cyber Event Radar server:', err);
  process.exit(1);
});
