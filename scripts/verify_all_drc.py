import subprocess
import json
import os
import tempfile

KICAD_CLI = r"C:\Program Files\KiCad\10.0\bin\kicad-cli.exe"

boards = [
    ("Carrier Card (icio500_carrier.kicad_pcb)", "kicad/icio500_carrier.kicad_pcb", "drc_carrier_verify.json"),
    ("Satellite PCB (icio500_satellite.kicad_pcb)", "kicad/icio500_satellite.kicad_pcb", "drc_satellite_verify.json"),
    ("Encoder Daughtercard (icio500_encoder.kicad_pcb)", "kicad/icio500_encoder.kicad_pcb", "drc_encoder_verify.json"),
]

print("==================================================")
print("   FULL THREE-BOARD DRC VERIFICATION REPORT (R3)  ")
print("==================================================")

with tempfile.TemporaryDirectory(prefix="icio500_drc_") as tmpdir:
    for title, path, rpt_name in boards:
        rpt = os.path.join(tmpdir, rpt_name)
        print(f"\n--- Checking {title} ---")
        cmd = [KICAD_CLI, "pcb", "drc", "--format", "json", "-o", rpt, path]
        subprocess.run(cmd, check=True)
        with open(rpt, 'r', encoding='utf-8') as f:
            d = json.load(f)
        violations = d.get('violations', [])
        unconn = d.get('unconnected_items', [])

        errors = [v for v in violations if v.get('severity') == 'error' and v.get('type') not in ('lib_footprint_mismatch', 'lib_footprint_issues')]
        design_warnings = [v for v in violations if v.get('severity') == 'warning' and v.get('type') not in ('lib_footprint_mismatch', 'lib_footprint_issues')]
        lib_warnings = [v for v in violations if v.get('type') in ('lib_footprint_mismatch', 'lib_footprint_issues')]

        print(f"  Unconnected Items : {len(unconn)}")
        print(f"  Design Errors     : {len(errors)}")
        print(f"  Design Warnings   : {len(design_warnings)}")
        print(f"  Library Warnings  : {len(lib_warnings)}")

        if len(errors) > 0:
            for v in errors:
                print(f"    [ERROR] {v.get('type')}: {v.get('description')}")
        else:
            print("  -> ZERO ELECTRICAL/CLEARANCE DRC ERRORS!")

print("\n==================================================")
