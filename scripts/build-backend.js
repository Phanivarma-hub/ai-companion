const { execSync } = require('child_process');
const path = require('path');

const backendDir = path.join(__dirname, '..', 'backend');

function getPythonCmd() {
  const cmds = ['python', 'py', 'python3'];
  for (const cmd of cmds) {
    try {
      execSync(`"${cmd}" --version`, { stdio: 'ignore' });
      return cmd;
    } catch (e) {
      // ignore
    }
  }
  throw new Error('Python not found on system. Please install Python.');
}

try {
  const python = getPythonCmd();
  console.log(`Using Python command: ${python}`);

  console.log('Installing Python requirements (including PyInstaller)...');
  execSync(`"${python}" -m pip install -r requirements.txt`, { cwd: backendDir, stdio: 'inherit' });

  console.log('Running PyInstaller...');
  execSync(`"${python}" -m PyInstaller backend.spec --clean -y`, { cwd: backendDir, stdio: 'inherit' });
  
  console.log('Backend build completed successfully.');
} catch (err) {
  console.error('Failed to build backend:', err.message);
  process.exit(1);
}
