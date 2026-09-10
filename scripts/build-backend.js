const { execSync } = require('child_process');
const path = require('path');

const fs = require('fs');

const rootDir = path.join(__dirname, '..');
const backendDir = path.join(rootDir, 'backend');

function getPythonCmd() {
  // 1. Check local virtual environments first
  const venvCandidates = [
    path.join(backendDir, '.venv', 'Scripts', 'python.exe'),
    path.join(rootDir, '.venv', 'Scripts', 'python.exe'),
    path.join(rootDir, 'venv', 'Scripts', 'python.exe'),
  ];

  for (const candidate of venvCandidates) {
    if (fs.existsSync(candidate)) {
      try {
        execSync(`"${candidate}" --version`, { stdio: 'ignore' });
        return candidate;
      } catch (e) {
        // Continue
      }
    }
  }

  // 2. Test global commands and ensure PyInstaller is available
  const globalCmds = ['py', 'python', 'python3'];
  for (const cmd of globalCmds) {
    try {
      execSync(`"${cmd}" -c "import sqlite_vec, PyInstaller"`, { stdio: 'ignore' });
      return cmd;
    } catch (e) {
      // Continue
    }
  }

  // 3. Fallback to any working python command
  for (const cmd of globalCmds) {
    try {
      execSync(`"${cmd}" --version`, { stdio: 'ignore' });
      return cmd;
    } catch (e) {
      // Continue
    }
  }

  throw new Error('Valid Python environment with PyInstaller and dependencies not found. Please run within your virtual environment.');
}

try {
  const python = getPythonCmd();
  console.log(`[BUILD] Using Python environment: ${python}`);

  console.log('[BUILD] Running PyInstaller with MEIKO_PRODUCTION_BUILD=1...');
  execSync(`"${python}" -m PyInstaller backend.spec --clean -y`, {
    cwd: backendDir,
    stdio: 'inherit',
    env: {
      ...process.env,
      MEIKO_PRODUCTION_BUILD: '1'
    }
  });

  console.log('[OK] Backend build completed successfully in backend/dist/meiko-backend.');
} catch (err) {
  console.error('[ERROR] Failed to build backend:', err.message);
  process.exit(1);
}

