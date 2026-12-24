# Windows x64 build

Use the virtual environment from README.md. Run from the repository root.

```powershell
.\.venv\Scripts\python.exe -m pip install pyinstaller==6.22.3
.\.venv\Scripts\python.exe -m PyInstaller --clean --onedir --windowed --noupx --add-data "tablet.html:." --add-data "voice:voice" AETHER.pyw
Copy-Item Licenses dist/AETHER -Recurse
Copy-Item Guide.txt dist/AETHER/README.txt
Copy-Item DesktopOnly.cmd dist/AETHER/
$p = Start-Process dist/AETHER/AETHER.exe -ArgumentList '--test' -Wait -PassThru
if ($p.ExitCode -ne 0) { throw 'Self-test failed' }
Compress-Archive dist/AETHER AETHER-IV-local-win64.zip
```

Build in a clean checkout. Check third-party notices against the versions installed. Never include personal settings, passphrases or test logs. The packaged self-test uses local simulated telemetry.
