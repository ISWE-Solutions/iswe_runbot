"""Turn the collected Python requirements into what pip must install in an Odoo image.

Runs inside the image build (`python3 requirements_filter.py requirements.txt`; standard library
only), so it sees what that Odoo image already has. Manifests may list import names (Odoo accepts
`PIL`, `dateutil`, ...), which pip cannot install: a name the image already provides, as a pip
distribution or as an importable module, is skipped; a known import name is translated to its
pip name. Prints the lines to install; what it skipped goes to stderr for the build log."""
import importlib
import importlib.metadata
import re
import sys

# import name -> pip distribution, for names whose two differ
PIP_NAMES = {
    "PIL": "Pillow", "dateutil": "python-dateutil", "yaml": "PyYAML", "cv2": "opencv-python-headless",
    "sklearn": "scikit-learn", "bs4": "beautifulsoup4", "Crypto": "pycryptodome", "jwt": "PyJWT",
    "OpenSSL": "pyOpenSSL", "magic": "python-magic", "docx": "python-docx", "pptx": "python-pptx",
    "ldap": "python-ldap", "serial": "pyserial", "usb": "pyusb", "zmq": "pyzmq",
    "dotenv": "python-dotenv", "git": "GitPython", "slugify": "python-slugify",
    "stdnum": "python-stdnum", "google.protobuf": "protobuf", "fitz": "PyMuPDF",
    "barcode": "python-barcode", "Levenshtein": "python-Levenshtein", "lxml_html_clean": "lxml-html-clean",
}
_NAME = re.compile(r"^\s*([A-Za-z0-9][A-Za-z0-9._-]*)(.*)$")


def present(name: str) -> bool:
    try:
        importlib.metadata.version(name)
        return True
    except importlib.metadata.PackageNotFoundError:
        pass
    try:
        importlib.import_module(name)
        return True
    except Exception:  # noqa: BLE001 — ImportError, or a module that fails on import
        return False


def to_install(lines: list[str], have=present) -> tuple[list[str], list[str]]:
    """(lines for pip, notes on what was skipped or renamed). A pinned line (`numpy==2.1`) is
    always installed, so the pin wins over what the image has."""
    out, notes = [], []
    for line in lines:
        m = _NAME.match(line)
        if not m:
            continue
        name, rest = m.group(1), m.group(2).strip()
        if not rest and have(name):
            notes.append(f"{name}: already in the Odoo image")
            continue
        pip_name = PIP_NAMES.get(name, name)
        if pip_name != name:
            notes.append(f"{name}: installed as {pip_name}")
        wanted = pip_name + rest
        if wanted not in out:
            out.append(wanted)
    return out, notes


def main(path: str) -> None:
    with open(path, encoding="utf-8") as f:
        lines, notes = to_install([l.strip() for l in f if l.strip()])
    for n in notes:
        print(n, file=sys.stderr)
    print("\n".join(lines))


if __name__ == "__main__":
    main(sys.argv[1])
