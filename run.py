"""Пересобрать эксперимент целиком. Запускать из распакованной копии проекта."""
import subprocess
import sys
from pathlib import Path

if __name__=='__main__':
    folder=Path(__file__).resolve().parent
    for step in ('generate','train','analysis','check','build'):
        print(step,flush=True)
        subprocess.run([sys.executable,str(folder/'src'/(step+'.py'))],cwd=folder,check=True)
