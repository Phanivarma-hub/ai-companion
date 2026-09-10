const fs = require('fs');
const path = require('path');
const { execSync } = require('child_process');

const rootDir = path.join(__dirname, '..');
const backendDir = path.join(rootDir, 'backend');

console.log('====================================================');
console.log('   MEIKO Standalone Build - Preflight Verification  ');
console.log('====================================================\n');

let failed = false;

function check(title, fn) {
  try {
    const result = fn();
    console.log(`  [PASS] ${title}${result ? ' (' + result + ')' : ''}`);
  } catch (err) {
    console.error(`  [FAIL] ${title}: ${err.message}`);
    failed = true;
  }
}

// 1. Node.js & npm
check('Node.js runtime', () => process.version);

// 2. Python environment
let pythonCmd = 'py';
const venvPath = path.join(backendDir, '.venv', 'Scripts', 'python.exe');
const rootVenv = path.join(rootDir, '.venv', 'Scripts', 'python.exe');
if (fs.existsSync(venvPath)) {
  pythonCmd = venvPath;
} else if (fs.existsSync(rootVenv)) {
  pythonCmd = rootVenv;
}

check('Python environment', () => {
  const version = execSync(`"${pythonCmd}" --version`, { encoding: 'utf8' }).trim();
  return `${pythonCmd} -> ${version}`;
});

// 3. PyInstaller
check('PyInstaller available', () => {
  const out = execSync(`"${pythonCmd}" -m PyInstaller --version`, { encoding: 'utf8' }).trim();
  return `v${out}`;
});

// 4. FastAPI & Uvicorn
check('FastAPI & Uvicorn packages', () => {
  execSync(`"${pythonCmd}" -c "import fastapi, uvicorn, pydantic"`, { stdio: 'ignore' });
  return 'OK';
});

// 5. sqlite-vec extension and binary loading
check('sqlite-vec native extension (vec0)', () => {
  const out = execSync(`"${pythonCmd}" -c "import sqlite_vec, sqlite3; conn = sqlite3.connect(':memory:'); conn.enable_load_extension(True); sqlite_vec.load(conn); print(conn.execute('select vec_version()').fetchone()[0])"`, { encoding: 'utf8' }).trim();
  return `vec_version: ${out}`;
});

// 6. Playwright package
check('Playwright package', () => {
  execSync(`"${pythonCmd}" -c "import playwright"`, { stdio: 'ignore' });
  return 'OK';
});

// 7. Chromium browser
check('Playwright Chromium binary', () => {
  const out = execSync(`"${pythonCmd}" -c "from playwright.sync_api import sync_playwright; p = sync_playwright().start(); print(p.chromium.executable_path); p.stop()"`, { encoding: 'utf8' }).trim();
  if (!fs.existsSync(out)) throw new Error(`Chromium executable missing at ${out}`);
  return out;
});

// 8. Critical backend assets
const requiredFiles = [
  path.join(backendDir, 'Tenglish.md'),
  path.join(backendDir, 'prompt.md'),
  path.join(backendDir, 'config', 'defaults.json'),
  path.join(backendDir, 'personality', 'personalities', 'alfred.json'),
  path.join(backendDir, 'backend.spec'),
  path.join(rootDir, 'vite.config.ts'),
  path.join(rootDir, 'renderer', 'orb-entry.tsx')
];

for (const file of requiredFiles) {
  const rel = path.relative(rootDir, file);
  check(`File exists: ${rel}`, () => {
    if (!fs.existsSync(file)) throw new Error(`Missing file: ${rel}`);
    return `${fs.statSync(file).size} bytes`;
  });
}

console.log('\n----------------------------------------------------');
if (failed) {
  console.error('[STATUS] Preflight checks FAILED. Please resolve errors before packaging.');
  process.exit(1);
} else {
  console.log('[STATUS] All preflight checks PASSED! System is ready for build.');
}
