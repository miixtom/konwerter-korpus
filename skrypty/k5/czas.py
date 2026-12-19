"""Czas ścienny i szczyt sumy RSS całego drzewa, w tym trwałych JVM."""
from pathlib import Path
import subprocess
import sys
import time

import psutil

start=time.monotonic()
peak=0
with subprocess.Popen(sys.argv[2:]) as p:
    root=psutil.Process(p.pid)
    while p.poll() is None:
        try:
            procs=[root]+root.children(recursive=True)
        except psutil.NoSuchProcess:
            break
        total=0
        for proc in procs:
            try:
                total+=proc.memory_info().rss
            except psutil.NoSuchProcess:
                pass
        peak=max(peak,total)
        time.sleep(.1)
    if p.wait()!=0:
        raise SystemExit(p.returncode)
Path(sys.argv[1]).write_text(f'{time.monotonic()-start:.3f} {peak//1024}\n')
