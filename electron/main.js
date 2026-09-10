const { app, BrowserWindow, ipcMain, Menu, Tray, shell, nativeImage, globalShortcut, session, desktopCapturer, safeStorage } = require('electron');
const path = require('path');
const fs = require('fs');
const Store = require('electron-store');
const BackendManager = require('./backend-manager');

// Bypass Chromium's autoplay policy to allow AudioContext creation/resuming without user gesture
app.commandLine.appendSwitch('autoplay-policy', 'no-user-gesture-required');

// Initialize electron-store
const store = new Store();

let mainWindow = null;
let splashWindow = null;
let tray = null;
let isQuitting = false;
let backendManager = null;
let isBackendReady = false;

// Determine app root folder path
const appRoot = path.join(__dirname, '..');

// Initialize Backend Manager
backendManager = new BackendManager(appRoot);

function createSplashWindow() {
  splashWindow = new BrowserWindow({
    width: 450,
    height: 350,
    transparent: true,
    frame: false,
    alwaysOnTop: true,
    webPreferences: {
      nodeIntegration: false,
      contextIsolation: true
    }
  });

  splashWindow.loadFile(path.join(appRoot, 'renderer', 'loading.html'));
  
  splashWindow.on('closed', () => {
    splashWindow = null;
  });
}

function createMainWindow() {
  mainWindow = new BrowserWindow({
    width: 1400,
    height: 900,
    show: false,
    backgroundColor: '#0a0a16', // Dark space theme matching style.css
    webPreferences: {
      preload: path.join(__dirname, 'preload.js'),
      nodeIntegration: false,
      contextIsolation: true
    }
  });

  mainWindow.loadFile(path.join(appRoot, 'renderer', 'index.html'));

  mainWindow.once('ready-to-show', () => {
    if (splashWindow) {
      splashWindow.close();
    }
    mainWindow.show();
  });

  // Intercept the close button (X) and hide window to tray instead of quitting
  mainWindow.on('close', (event) => {
    if (!isQuitting) {
      event.preventDefault();
      mainWindow.hide();
    }
  });

  mainWindow.on('closed', () => {
    mainWindow = null;
  });
}

function setupTray() {
  const iconPath = path.join(appRoot, 'renderer', 'assets', 'icon.png');
  let trayIcon;
  
  if (fs.existsSync(iconPath)) {
    trayIcon = nativeImage.createFromPath(iconPath).resize({ width: 16, height: 16 });
  } else {
    // Generate a 16x16 transparent image fallback so Electron never crashes
    trayIcon = nativeImage.createEmpty();
  }

  tray = new Tray(trayIcon);
  tray.setToolTip('Meiko - Realtime AI Companion');

  const contextMenu = Menu.buildFromTemplate([
    {
      label: 'Open Meiko',
      click: () => {
        if (mainWindow) {
          mainWindow.show();
          mainWindow.focus();
        }
      }
    },
    {
      label: 'Restart Backend',
      click: () => {
        if (backendManager) {
          backendManager.stop();
          setTimeout(() => {
            backendManager.start();
            isBackendReady = false;
            if (mainWindow) {
              mainWindow.webContents.send('backend-ready', false);
            }
            startHealthCheckPoll();
          }, 1000);
        }
      }
    },
    { type: 'separator' },
    {
      label: 'Quit',
      click: () => {
        shutdownApp();
      }
    }
  ]);

  tray.setContextMenu(contextMenu);
  
  // Double-clicking the tray icon opens the main window
  tray.on('double-click', () => {
    if (mainWindow) {
      mainWindow.show();
      mainWindow.focus();
    }
  });
}

function pollBackendHealth(callback, attempt = 1) {
  const http = require('http');
  
  const req = http.get('http://127.0.0.1:8000/health', (res) => {
    if (res.statusCode === 200) {
      callback(true);
    } else {
      retry();
    }
  });

  req.on('error', () => {
    retry();
  });

  // Set a 2-second timeout to prevent indefinite hanging (e.g. on dead/unresponsive sockets)
  req.setTimeout(2000, () => {
    req.destroy();
  });

  function retry() {
    if (attempt > 60) {
      callback(false);
    } else {
      setTimeout(() => pollBackendHealth(callback, attempt + 1), 1000);
    }
  }
}

function startHealthCheckPoll() {
  pollBackendHealth((success) => {
    if (success) {
      isBackendReady = true;
      console.log('Backend is up and running!');
      
      // Notify renderer
      if (mainWindow) {
        mainWindow.webContents.send('backend-ready', true);
      } else {
        createMainWindow();
      }
    } else {
      console.error('Backend health check timed out.');
      // Show user-friendly dialog if possible or log
      if (splashWindow && !splashWindow.isDestroyed()) {
        splashWindow.webContents.executeJavaScript(`
          const el = document.getElementById('status-msg');
          if (el) {
            el.innerText = 'Backend failed to start. Check %LOCALAPPDATA%\\\\MEIKO\\\\logs\\\\backend.log';
            el.style.color = '#ef4444';
          }
        `).catch(() => {});
      }
    }
  });
}

function shutdownApp() {
  isQuitting = true;
  if (backendManager) {
    backendManager.stop();
  }
  app.quit();
}

// Ensure single instance lock
const gotTheLock = app.requestSingleInstanceLock();
if (!gotTheLock) {
  app.quit();
} else {
  app.on('second-instance', () => {
    if (mainWindow) {
      if (mainWindow.isMinimized()) mainWindow.restore();
      mainWindow.show();
      mainWindow.focus();
    }
  });

  // App Lifecycle Hook
  app.whenReady().then(() => {
    // Configure screen sharing / display media request handler for getDisplayMedia()
    session.defaultSession.setDisplayMediaRequestHandler(async (request, callback) => {
      try {
        const sources = await desktopCapturer.getSources({ types: ['screen', 'window'] });
        if (sources && sources.length > 0) {
          // Prefer entire display screen over individual windows
          const screenSource = sources.find(s => s.id.startsWith('screen:')) || sources[0];
          callback({ video: screenSource });
        } else {
          callback({ video: null });
        }
      } catch (err) {
        console.error('Error in setDisplayMediaRequestHandler:', err);
        callback({ video: null });
      }
    });

    // Automatically grant media & display capture permissions for renderer
    session.defaultSession.setPermissionRequestHandler((webContents, permission, callback) => {
      if (['media', 'display-capture', 'notifications'].includes(permission)) {
        return callback(true);
      }
      callback(true);
    });

    // Register global quit shortcut Ctrl+Shift+Q
    globalShortcut.register('CommandOrControl+Shift+Q', () => {
      shutdownApp();
    });

    createSplashWindow();
    
    // Start Python Backend
    backendManager.start();
    
    // Poll Health Check
    startHealthCheckPoll();
    
    // Setup System Tray
    setupTray();

    app.on('activate', () => {
      if (BrowserWindow.getAllWindows().length === 0) {
        if (isBackendReady) {
          createMainWindow();
        } else {
          createSplashWindow();
        }
      }
    });
  });
}

app.on('will-quit', () => {
  globalShortcut.unregisterAll();
  if (backendManager) {
    backendManager.stop();
  }
});

// IPC Handler Registrations
ipcMain.on('open-external', (event, url) => {
  shell.openExternal(url);
});

// Synchronous electron-store bindings for renderer
ipcMain.on('store-get-sync', (event, key) => {
  event.returnValue = store.get(key);
});

ipcMain.on('store-set-sync', (event, key, val) => {
  store.set(key, val);
  event.returnValue = true;
});

ipcMain.on('store-delete-sync', (event, key) => {
  store.delete(key);
  event.returnValue = true;
});

// Secure synchronous electron-store bindings
ipcMain.on('safe-store-get-sync', (event, key) => {
  const val = store.get(key);
  if (!val) {
    event.returnValue = null;
    return;
  }
  if (safeStorage.isEncryptionAvailable()) {
    try {
      event.returnValue = safeStorage.decryptString(Buffer.from(val, 'base64'));
      return;
    } catch (e) {
      console.error('Failed to decrypt value for key:', key, e);
      event.returnValue = val;
      return;
    }
  }
  event.returnValue = val;
});

ipcMain.on('safe-store-set-sync', (event, key, val) => {
  if (!val) {
    store.delete(key);
    event.returnValue = true;
    return;
  }
  if (safeStorage.isEncryptionAvailable()) {
    const encrypted = safeStorage.encryptString(val);
    store.set(key, encrypted.toString('base64'));
  } else {
    store.set(key, val);
  }
  event.returnValue = true;
});

ipcMain.on('safe-store-delete-sync', (event, key) => {
  store.delete(key);
  event.returnValue = true;
});

// electron-store bindings
ipcMain.handle('store-get', (event, key) => {
  return store.get(key);
});

ipcMain.handle('store-set', (event, key, val) => {
  store.set(key, val);
  return true;
});

ipcMain.handle('store-delete', (event, key) => {
  store.delete(key);
  return true;
});

ipcMain.handle('get-backend-status', () => {
  return isBackendReady;
});

// Startup auto-launch setup
ipcMain.on('set-launch-on-startup', (event, value) => {
  app.setLoginItemSettings({
    openAtLogin: value,
    path: app.getPath('exe')
  });
});

ipcMain.handle('get-launch-on-startup', () => {
  return app.getLoginItemSettings().openAtLogin;
});

// Local storage migration handler
ipcMain.handle('migrate-local-storage', (event, data) => {
  try {
    for (const [key, value] of Object.entries(data)) {
      // Avoid overwriting already existing settings in electron-store
      if (!store.has(key)) {
        store.set(key, value);
      }
    }
    console.log('[*] Successfully migrated local storage data to Electron app config.');
    return true;
  } catch (err) {
    console.error('[!] Failed to migrate local storage:', err);
    return false;
  }
});

ipcMain.on('log-renderer', (event, level, message) => {
  const logMsg = `[Renderer][${level.toUpperCase()}][${new Date().toISOString()}] ${message}`;
  console.log(logMsg);
  try {
    const isPackaged = app ? app.isPackaged : false;
    const logsDir = isPackaged
      ? path.join(process.env.LOCALAPPDATA || (process.env.USERPROFILE ? path.join(process.env.USERPROFILE, 'AppData', 'Local') : ''), 'MEIKO', 'logs')
      : path.join(appRoot, 'logs');
    if (!fs.existsSync(logsDir)) {
      fs.mkdirSync(logsDir, { recursive: true });
    }
    const logFilePath = path.join(logsDir, 'app.log');
    fs.appendFileSync(logFilePath, logMsg + '\n');
  } catch (err) {
    console.error('Failed to write renderer log to app.log:', err);
  }
});

// Expose desktop screen capture sources to renderer
ipcMain.handle('get-desktop-sources', async () => {
  try {
    const sources = await desktopCapturer.getSources({ types: ['screen', 'window'] });
    return sources.map(s => ({
      id: s.id,
      name: s.name
    }));
  } catch (err) {
    console.error('Failed to get desktop sources:', err);
    return [];
  }
});
