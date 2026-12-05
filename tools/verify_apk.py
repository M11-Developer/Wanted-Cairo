#!/usr/bin/env python3
"""Verify the built APK: label, package, SDK, icon wiring.

Run:  /home/user/tools-venv/bin/python tools/verify_apk.py Dist/wanted_cairo.apk
Exit0 = all checks pass.
"""
import sys
import zipfile
import re


def main(path):
    ok = True

    def check(name, cond, detail=""):
        nonlocal ok
        print(("PASS " if cond else "FAIL ") + name + (f"  [{detail}]" if detail else ""))
        if not cond:
            ok = False

    zf = zipfile.ZipFile(path)
    names = zf.namelist()
    check("entry count > 300", len(names) > 300, str(len(names)))

    # AndroidManifest.xml (binary AXML) — decode strings crudely for checks
    raw = zf.read("AndroidManifest.xml")
    # package name appears as UTF-16/UTF-8 string pool entries
    pkg_ok = b"com.meleven.wantedcairo" in raw or b"c\x00o\x00m\x00.\x00m\x00e\x00l\x00e\x00v\x00e\x00n" in raw
    check("package com.meleven.wantedcairo", pkg_ok)

    # proper label: app_name string resource + product name in globalgamemanagers
    try:
        from pyaxmlparser import APK
        a = APK(path)
        nm = a.get_app_name()
        check("app display name", nm == "WANTED: CAIRO", repr(nm))
        check("package (pyaxmlparser)", a.package == "com.meleven.wantedcairo", a.package)
    except Exception as e:
        check("pyaxmlparser parse", False, str(e))

    # icon resources present — modern AAPT2 may obfuscate res/ names, so accept
    # either classic mipmap paths or the adaptive-icon XML + PNG payload
    mip = [n for n in names if "mipmap" in n or n.endswith("ic_launcher.png")]
    res_xml = [n for n in names if n.startswith("res/") and n.endswith(".xml")]
    res_png = [n for n in names if n.startswith("res/") and n.endswith(".png")]
    big_png = [n for n in res_png if zf.getinfo(n).file_size > 20000]
    check("launcher icon resource",
          len(mip) > 0 or (len(res_xml) >= 1 and len(big_png) >= 1),
          f"mipmap={len(mip)} res_xml={len(res_xml)} big_png={len(big_png)}")

    # IL2CPP binaries
    check("libil2cpp.so present", any("libil2cpp.so" in n for n in names))
    check("globalgamemanagers present", any(n.endswith("globalgamemanagers") for n in names))

    # product name baked into globalgamemanagers
    ggm = next((n for n in names if n.endswith("globalgamemanagers")), None)
    if ggm:
        data = zf.read(ggm)
        check("productName WANTED: CAIRO in data",
              b"WANTED: CAIRO" in data or "WANTED: CAIRO".encode("utf-16-le") in data)

    print("\nRESULT:", "ALL PASS" if ok else "FAILURES PRESENT")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1] if len(sys.argv) > 1 else "Dist/wanted_cairo.apk"))
