#!/usr/bin/env python3
"""Downloads the Python runtime for the browser exercises into vendor/pyodide (about 10 MB).
The site then needs no other server for it. A download with a wrong checksum is refused."""
import base64, hashlib, io, sys, tarfile, urllib.request
from pathlib import Path

URL = "https://registry.npmjs.org/pyodide/-/pyodide-0.29.0.tgz"
SHA512 = "ObIvsTmcrxAWKg+FT1GjfSdDmQc5CabnYe/nn5BCuhr9BVVITeQ24DBdZuG5B2tIiAZ9YonBpnDB7cmHZyd2Rw=="
FILES = ["pyodide.js", "pyodide.asm.js", "pyodide.asm.wasm", "python_stdlib.zip", "pyodide-lock.json"]

out = Path(sys.argv[1] if len(sys.argv) > 1 else "vendor/pyodide")
data = urllib.request.urlopen(URL, timeout=180).read()
if base64.b64encode(hashlib.sha512(data).digest()).decode() != SHA512:
    sys.exit("Refused: the download does not match its checksum.")
out.mkdir(parents=True, exist_ok=True)
with tarfile.open(fileobj=io.BytesIO(data)) as t:
    for f in FILES:
        (out / f).write_bytes(t.extractfile(f"package/{f}").read())
print("ready:", out)
