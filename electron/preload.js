const { contextBridge, ipcRenderer } = require('electron');

contextBridge.exposeInMainWorld('electronAPI', {
  openExternal: (url) => ipcRenderer.send('open-external', url),
  store: {
    get: (key) => ipcRenderer.sendSync('store-get-sync', key),
    set: (key, val) => ipcRenderer.sendSync('store-set-sync', key, val),
    delete: (key) => ipcRenderer.sendSync('store-delete-sync', key)
  },
  safeStore: {
    get: (key) => ipcRenderer.sendSync('safe-store-get-sync', key),
    set: (key, val) => ipcRenderer.sendSync('safe-store-set-sync', key, val),
    delete: (key) => ipcRenderer.sendSync('safe-store-delete-sync', key)
  },
  getBackendStatus: () => ipcRenderer.invoke('get-backend-status'),
  onBackendReady: (callback) => ipcRenderer.on('backend-ready', (_event, value) => callback(value)),
  setLaunchOnStartup: (value) => ipcRenderer.send('set-launch-on-startup', value),
  getLaunchOnStartup: () => ipcRenderer.invoke('get-launch-on-startup'),
  migrateLocalStorage: (data) => ipcRenderer.invoke('migrate-local-storage', data),
  logRenderer: (level, message) => ipcRenderer.send('log-renderer', level, message),
  getDesktopSources: () => ipcRenderer.invoke('get-desktop-sources')
});
