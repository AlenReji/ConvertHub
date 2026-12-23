# ConvertHub v1.0.0

Personal offline file conversion workspace for Ubuntu/Linux and Windows. Premium dark theme, original ConvertHub logo, drag-and-drop and optional light theme. Runs at http://127.0.0.1:8000.

## Linux (Ubuntu / Debian)

```bash
sudo apt update
sudo apt install python3 python3-venv python3-pip libreoffice-writer tesseract-ocr tesseract-ocr-eng
bash setup.sh
bash start.sh
```

Optional: run `bash install-launcher.sh` to add ConvertHub to the applications menu.

## Windows
Install 64-bit Python 3.12, LibreOffice and (for OCR) Tesseract with English language data. Run `setup.bat`, then `start.bat`.

## Tools
PDF to Word, Word to PDF, PDF to JPG/PNG, Images to PDF, Image to JPG/JPEG/PNG, Merge PDFs, Split PDF, Lossless PDF compression, Resize image, Compress image, Word to JPG, and OCR (image or scanned PDF to Word).

Files are processed locally on the machine running the server. Internet is needed for initial dependency installation. Multiple output files are returned in a ZIP. The 100 MB request limit includes upload overhead. Resize preserves aspect ratio; lossy image compression produces JPG. Lossless PDF compression may not reduce file size. OCR and PDF-to-Word layouts may differ from the input. Close the terminal or press Ctrl+C to stop the server. Use trusted files only; the service is intended for private loopback access, not public hosting.

## Release baseline
Built from the saved Linux edition and the earlier Ubuntu setup, not a direct copy of the current installation on Alen's computer. Dependencies are not bundled. The earlier Ubuntu installation successfully converted JPG to PDF; this consolidated version needs end-to-end testing, especially on Windows.
