const { spawn } = require('child_process');
const path = require('path');
const fs = require('fs');
const { app } = require('electron');

class BackendManager {
  constructor(appRoot) {
    this.appRoot = appRoot;
    this.backendDir = path.join(appRoot, 'backend');
    this.logsDir = path.join(appRoot, 'logs');
    this.backendProcess = null;
  }

  detectPython() {
    const { execSync } = require('child_process');
    const venvCandidates = [
      path.join(this.backendDir, '.venv', 'Scripts', 'python.exe'),
      path.join(this.backendDir, '.venv', 'bin', 'python'),
      path.join(this.appRoot, '.venv', 'Scripts', 'python.exe'),
      path.join(this.appRoot, '.venv', 'bin', 'python'),
      path.join(this.appRoot, 'venv', 'Scripts', 'python.exe'),
      path.join(this.appRoot, 'venv', 'bin', 'python')
    ];

    // 1. Check local virtual environments first
    for (const candidate of venvCandidates) {
      if (fs.existsSync(candidate)) {
        return candidate;
      }
    }

    // 2. Test global commands and return the first one that actually works
    const globalCommands = ['python', 'py', 'python3'];
    for (const cmd of globalCommands) {
      try {
        execSync(`"${cmd}" --version`, { stdio: 'ignore' });
        return cmd;
      } catch (e) {
        // Continue to next command
      }
    }

    return 'python'; // absolute fallback
  }

  killProcessOnPort(port, appLogStream) {
    const { execSync } = require('child_process');
    const log = (msg) => {
      console.log(msg);
      if (appLogStream) {
        appLogStream.write(`[${new Date().toISOString()}] ${msg}\n`);
      }
    };

    log(`Checking for processes occupying port ${port}...`);
    try {
      if (process.platform === 'win32') {
        const output = execSync('netstat -ano', { encoding: 'utf8' });
        const lines = output.split('\n');
        const pidsToKill = new Set();
        for (const line of lines) {
          if (line.includes(`:${port}`)) {
            const parts = line.trim().split(/\s+/);
            if (parts.length >= 5) {
              const state = parts[3];
              const pid = parts[4];
              if (state === 'LISTENING' && pid && pid !== '0') {
                pidsToKill.add(pid);
              }
            }
          }
        }
        if (pidsToKill.size > 0) {
          for (const pid of pidsToKill) {
            log(`Killing process ${pid} occupying port ${port}...`);
            try {
              execSync(`taskkill /F /PID ${pid}`);
              log(`Successfully killed process ${pid}.`);
            } catch (err) {
              log(`Failed to kill process ${pid}: ${err.message}`);
            }
          }
        } else {
          log(`No processes found listening on port ${port}.`);
        }
      } else {
        try {
          log(`Attempting to kill any process listening on port ${port} using lsof...`);
          execSync(`lsof -t -i:${port} | xargs kill -9`, { stdio: 'ignore' });
          log(`Successfully freed port ${port}.`);
        } catch (err) {
          log(`No active processes found on port ${port} or failed to kill: ${err.message}`);
        }
      }
    } catch (e) {
      log(`Error while trying to free port ${port}: ${e.message}`);
    }
  }

  start() {
    // Ensure logs directory exists
    if (!fs.existsSync(this.logsDir)) {
      fs.mkdirSync(this.logsDir, { recursive: true });
    }

    const logStream = fs.createWriteStream(path.join(this.logsDir, 'backend.log'), { flags: 'a' });
    const appLogStream = fs.createWriteStream(path.join(this.logsDir, 'app.log'), { flags: 'a' });

    appLogStream.write(`[${new Date().toISOString()}] Starting backend manager...\n`);

    // Make room on port 8000 before starting
    this.killProcessOnPort(8000, appLogStream);

    const isPackaged = app ? app.isPackaged : false;
    
    // Retrieve secure API keys to pass as environment variables
    const { safeStorage } = require('electron');
    const Store = require('electron-store');
    const store = new Store();
    
    const getDecrypted = (key) => {
      const val = store.get(key);
      if (!val) return '';
      try {
        if (safeStorage.isEncryptionAvailable()) {
          return safeStorage.decryptString(Buffer.from(val, 'base64'));
        }
      } catch (e) {
        return val;
      }
      return val;
    };

    const secureEnv = {
      GEMINI_API_KEY: getDecrypted('gemini_api_key'),
      SERPER_API_KEY: getDecrypted('serper_api_key'),
      OPEN_WEATHER_API_KEY: getDecrypted('open_weather_api_key'),
      GOOGLE_CLIENT_ID: getDecrypted('google_client_id'),
      GOOGLE_CLIENT_SECRET: getDecrypted('google_client_secret')
    };

    let command = '';
    let args = [];
    let cwd = this.backendDir;

    if (isPackaged) {
      // In production, run the bundled executable
      command = path.join(process.resourcesPath, 'meiko-backend', 'meiko-backend.exe');
      if (!fs.existsSync(command)) {
        appLogStream.write(`[ERROR] Bundled backend not found at ${command}\n`);
      } else {
        appLogStream.write(`[${new Date().toISOString()}] Launching bundled backend: ${command}\n`);
      }
      cwd = path.join(process.resourcesPath, 'meiko-backend');
    } else {
      command = this.detectPython();
      args = ['main.py'];
      appLogStream.write(`[${new Date().toISOString()}] Detected Python: ${command}\n`);
    }

    this.backendProcess = spawn(command, args, {
      cwd: cwd,
      env: { 
        ...process.env, 
        ...secureEnv,
        PYTHONUNBUFFERED: '1',
        MEIKO_PROD: isPackaged ? '1' : '0'
      }
    });

    this.backendProcess.stdout.pipe(logStream);
    this.backendProcess.stderr.pipe(logStream);

    // Also pipe to the parent terminal so the user can see backend logs directly
    this.backendProcess.stdout.on('data', (data) => {
      process.stdout.write(data);
    });
    this.backendProcess.stderr.on('data', (data) => {
      process.stderr.write(data);
    });

    this.backendProcess.on('error', (err) => {
      appLogStream.write(`[${new Date().toISOString()}] Backend process start error: ${err.message}\n`);
    });

    this.backendProcess.on('exit', (code, signal) => {
      appLogStream.write(`[${new Date().toISOString()}] Backend process exited with code ${code} and signal ${signal}\n`);
      this.backendProcess = null;
    });

    return this.backendProcess;
  }

  stop() {
    if (this.backendProcess) {
      console.log('Stopping Python backend...');
      this.backendProcess.kill();
      this.backendProcess = null;
    }
  }
}

module.exports = BackendManager;
