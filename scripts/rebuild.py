"""Rebuild all analyses and the standalone website; fail on any error."""
import subprocess,sys,os
from pathlib import Path
root=Path(__file__).resolve().parents[1]
env=dict(os.environ,OPENBLAS_NUM_THREADS='1',OMP_NUM_THREADS='1')
for script in ['analyze.py','extend.py','build_extended_report.py','build_port_map.py','validate_extended.py']:
    subprocess.run([sys.executable,str(root/'scripts'/script)],cwd=root,env=env,check=True)
