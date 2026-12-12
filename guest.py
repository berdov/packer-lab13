"""Check that the lab PID belongs to QEMU and uses the expected disk."""
from pathlib import Path
import subprocess
import sys

disk = Path(sys.argv[1]).resolve()
pidfile = disk.parent / 'guest.pid'
if not pidfile.exists():
    sys.exit(1)
pid = int(pidfile.read_text().strip())
result = subprocess.run(['ps', '-p', str(pid), '-o', 'command='],
                        text=True, capture_output=True)
if result.returncode == 1:
    sys.exit(1)
result.check_returncode()
if 'qemu-system-aarch64' not in result.stdout or f'file={disk},' not in result.stdout:
    print('Unexpected process for the recorded PID', file=sys.stderr)
    sys.exit(2)
print(f'pr13-web PID={pid}, disk={disk.name}')
