"""Signed firmware update with two slots (A/B) and rollback. Files stand in for flash memory.
   python3 ota.py                 runs all scenarios
Needs:  pip install cryptography"""
import hashlib, json, tempfile
from pathlib import Path

from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey


def make_release(key, version, image: bytes):
    """Build server: sign a manifest that fixes the version, size and hash."""
    manifest = json.dumps({"product": "envmon", "version": version, "size": len(image),
                           "sha256": hashlib.sha256(image).hexdigest()}).encode()
    return manifest, key.sign(manifest), image


class Device:
    def __init__(self, folder, public_key):
        self.dir, self.pub = Path(folder), public_key        # public key is built in
        self.save({"active": "A", "trying": None, "min_version": 1})
        (self.dir / "A").write_bytes(b"GOOD firmware v1")

    def save(self, s):                                       # write + rename: never half a file
        tmp = self.dir / "state.tmp"
        tmp.write_text(json.dumps(s)); tmp.replace(self.dir / "state.json")

    @property
    def state(self):
        return json.loads((self.dir / "state.json").read_text())

    def install(self, manifest, signature, image):
        try:
            self.pub.verify(signature, manifest)             # 1. who made it?
        except InvalidSignature:
            return "refused: bad signature"
        m, s = json.loads(manifest), self.state
        if m["product"] != "envmon":
            return "refused: wrong product"
        if m["version"] <= s["min_version"]:                 # 2. no downgrade
            return "refused: version is not newer"
        if len(image) != m["size"] or hashlib.sha256(image).hexdigest() != m["sha256"]:
            return "refused: image damaged"                  # 3. is it complete?
        slot = "B" if s["active"] == "A" else "A"
        (self.dir / slot).write_bytes(image)                 # 4. the old slot is untouched
        self.save(s | {"trying": slot, "new_version": m["version"]})
        return self.reboot()

    def reboot(self):
        s = self.state
        if not s["trying"]:
            return f"running slot {s['active']}"
        slot = s["trying"]
        self.save(s | {"trying": None})                      # 5. one try only
        if (self.dir / slot).read_bytes().startswith(b"GOOD"):     # 6. self-test passed
            self.save({"active": slot, "trying": None, "min_version": s["new_version"]})
            return f"updated: running slot {slot}, version {s['new_version']}"
        return f"rolled back: running slot {s['active']}"


if __name__ == "__main__":
    key, stranger = Ed25519PrivateKey.generate(), Ed25519PrivateKey.generate()
    with tempfile.TemporaryDirectory() as d:
        dev = Device(d, key.public_key())
        v2, v3 = make_release(key, 2, b"GOOD firmware v2"), make_release(key, 3, b"CRASH firmware v3")
        print("1 signed by a stranger :", dev.install(*make_release(stranger, 9, b"GOOD other")))
        print("2 one byte changed     :", dev.install(v2[0], v2[1], b"GOOD firmware vX"))
        print("3 valid version 2      :", dev.install(*v2))
        print("4 v3 fails its selftest:", dev.install(*v3))
        print("5 old v2 sent again    :", dev.install(*v2))
        print("6 after a power cut    :", dev.reboot())
