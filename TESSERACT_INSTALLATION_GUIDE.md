# Tesseract OCR Installation Guide

## Why Tesseract is Required

This system uses **Tesseract OCR** to extract text from handwritten answer sheets. Tesseract is a powerful, open-source OCR engine that can handle both typed and handwritten text.

## Installation Steps

### Option 1: Use the Included Installer (Recommended)

1. **Run the installer** in this workspace:
   - Double-click `tesseract-installer.exe`
   - Follow the installation wizard
   - **IMPORTANT**: Install to the default location: `C:\Program Files\Tesseract-OCR`

2. **Add Tesseract to PATH**:
   - Open System Properties → Environment Variables
   - Under "System variables", find and select "Path"
   - Click "Edit" → "New"
   - Add: `C:\Program Files\Tesseract-OCR`
   - Click "OK" on all dialogs

3. **Restart the application**:
   - Close the current terminal/command prompt
   - Open a new terminal
   - Run the application again

### Option 2: Download Latest Version

1. **Download Tesseract**:
   - Visit: https://github.com/UB-Mannheim/tesseract/wiki
   - Download the latest Windows installer (e.g., `tesseract-ocr-w64-setup-5.x.x.exe`)

2. **Install Tesseract**:
   - Run the downloaded installer
   - Install to: `C:\Program Files\Tesseract-OCR`
   - During installation, make sure to select "Add to PATH" option

3. **Verify Installation**:
   ```cmd
   tesseract --version
   ```
   You should see the Tesseract version information.

## Verify Installation

After installation, verify Tesseract is working:

```cmd
python -c "import pytesseract; print('Tesseract version:', pytesseract.get_tesseract_version())"
```

If you see a version number, Tesseract is installed correctly!

## Troubleshooting

### Error: "tesseract is not installed or it's not in your PATH"

**Solution**: Add Tesseract to your system PATH:
1. Find where Tesseract is installed (usually `C:\Program Files\Tesseract-OCR`)
2. Add that path to your system PATH environment variable
3. Restart your terminal/command prompt

### Error: "FileNotFoundError: [WinError 2] The system cannot find the file specified"

**Solution**: Tesseract executable is not found:
1. Verify Tesseract is installed: Check if `C:\Program Files\Tesseract-OCR\tesseract.exe` exists
2. If not, reinstall Tesseract
3. If yes, add the directory to PATH and restart

### Manual PATH Configuration

If automatic PATH setup didn't work:

1. Open Command Prompt as Administrator
2. Run:
   ```cmd
   setx /M PATH "%PATH%;C:\Program Files\Tesseract-OCR"
   ```
3. Restart your terminal

## Performance Notes

- **Tesseract is fast**: Typical processing time is 1-5 seconds per page
- **Handles handwriting**: Tesseract can process handwritten text, though accuracy depends on handwriting quality
- **No internet required**: All processing happens locally on your machine

## Next Steps

After installing Tesseract:
1. Restart the application
2. Try uploading an answer sheet
3. Processing should complete in seconds (not minutes!)

## Support

For more information about Tesseract:
- Official documentation: https://tesseract-ocr.github.io/tessdoc/
- GitHub repository: https://github.com/tesseract-ocr/tesseract
