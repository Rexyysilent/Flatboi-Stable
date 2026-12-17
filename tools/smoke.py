"""Compile the actual new coverage header from the supplied diff."""
from verify import ROOT, PATCH, sha, read, need
import tempfile, subprocess, os
from pathlib import Path
name = 'volume-cartographer/libs/flatboi/uv_coverage.hpp'
chunk=PATCH.read_bytes().split(b'+++ b/'+name.encode()+b'\n',1)[1].split(b'\ndiff --git ',1)[0]
data=b''.join(line[1:] for line in chunk.splitlines(True)[1:] if line.startswith(b'+'))
with tempfile.TemporaryDirectory() as tmp:
    h=Path(tmp)/'uv_coverage.hpp'
    h.write_bytes(data)
    need(sha(h)==read('patch-stable-v1.json')['files'][name], 'coverage header hash')
    exe=Path(tmp)/'check'
    subprocess.run([os.environ.get('CXX','c++'),'-std=c++20','-O2','-Wall','-Wextra','-I',tmp,
                    str(ROOT/'tools/guard.cpp'),'-o',str(exe)],check=True)
    subprocess.run([str(exe)],check=True)
