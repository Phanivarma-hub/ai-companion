const fs = require('fs');
const path = require('path');
const { execSync } = require('child_process');

const rootDir = path.join(__dirname, '..');
const targetDir = path.join(rootDir, 'build-resources', 'playwright', 'chromium');

console.log('[STAGE] Preparing Playwright Chromium browser for packaging...');

// Find Chromium path via Python Playwright or ms-playwright folder
let chromiumSourceDir = null;

try {
  // Query python playwright for installed executable path
  const pythonCmd = 'py';
  const out = execSync(`"${pythonCmd}" -c "from playwright.sync_api import sync_playwright; p = sync_playwright().start(); print(p.chromium.executable_path); p.stop()"`, {
    encoding: 'utf8'
  }).trim();

  if (out && fs.existsSync(out)) {
    chromiumSourceDir = path.dirname(out);
  }
} catch (e) {
  // Fallback to searching LocalAppData
}

if (!chromiumSourceDir) {
  const localAppData = process.env.LOCALAPPDATA || path.join(process.env.USERPROFILE, 'AppData', 'Local');
  const msPlaywrightDir = path.join(localAppData, 'ms-playwright');
  if (fs.existsSync(msPlaywrightDir)) {
    const entries = fs.readdirSync(msPlaywrightDir);
    const chromiumDirs = entries.filter(e => e.startsWith('chromium-')).sort().reverse();
    for (const cDir of chromiumDirs) {
      const candidates = [
        path.join(msPlaywrightDir, cDir, 'chrome-win64'),
        path.join(msPlaywrightDir, cDir, 'chrome-win')
      ];
      for (const cand of candidates) {
        if (fs.existsSync(path.join(cand, 'chrome.exe'))) {
          chromiumSourceDir = cand;
          break;
        }
      }
      if (chromiumSourceDir) break;
    }
  }
}

if (!chromiumSourceDir || !fs.existsSync(path.join(chromiumSourceDir, 'chrome.exe'))) {
  console.error('[ERROR] Playwright Chromium executable not found!');
  console.error('Please run: py -m playwright install chromium');
  process.exit(1);
}

console.log(`[STAGE] Found Playwright Chromium at: ${chromiumSourceDir}`);
console.log(`[STAGE] Staging into: ${targetDir}`);

fs.mkdirSync(targetDir, { recursive: true });

// Copy all files and folders recursively
function copyFolderSync(from, to) {
  fs.mkdirSync(to, { recursive: true });
  fs.readdirSync(from).forEach(element => {
    const stat = fs.lstatSync(path.join(from, element));
    if (stat.isFile()) {
      fs.copyFileSync(path.join(from, element), path.join(to, element));
    } else if (stat.isDirectory()) {
      copyFolderSync(path.join(from, element), path.join(to, element));
    }
  });
}

copyFolderSync(chromiumSourceDir, targetDir);

const destChrome = path.join(targetDir, 'chrome.exe');
if (fs.existsSync(destChrome)) {
  console.log(`[OK] Chromium successfully staged to ${targetDir} (${destChrome})`);
} else {
  console.error('[ERROR] Verification failed: chrome.exe was not created in destination.');
  process.exit(1);
}
