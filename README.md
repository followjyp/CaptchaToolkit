# Captcha Collection and Simple Recognition Tool

A toolkit for automatically collecting and simply recognizing captchas from Melon Ticket - Global. The tool includes two main functional modules: captcha collection and recognition.  
This project is more suitable for quickly preparing datasets. For deep learning solutions for corresponding captchas, please refer to [CapthcaDL](https://github.com/lstrhsu/CaptchaDL).

![Captcha Preview](https://github.com/lstrhsu/MyHost/blob/main/pics/captcha_130.png)

## Directory Structure
```
├── collect_captcha.py  # Captcha collection script
├── quick_ocr.py        # Captcha recognition script
├── requirements.txt    # Project dependencies
├── tests/              # pytest tests (no website access needed)
├── saved_captcha/      # Directory for saving captcha images
└── processed_captcha/  # Directory for processed captcha images
```

## Installation Steps

#### 1. Install Python Dependencies
```bash
pip install -r requirements.txt
```

#### 2. Install Tesseract-OCR

`quick_ocr.py` finds Tesseract automatically (`TESSERACT_CMD` env var → `PATH` → common install paths). If it lives somewhere else, pass `--tesseract /path/to/tesseract`.

Windows:
- Download and install [Tesseract-OCR](https://github.com/UB-Mannheim/tesseract/wiki)
- Default installation path: `C:\Program Files\Tesseract-OCR\`

macOS:
- Install using Homebrew:
  ```bash
  brew install tesseract
  ```
- Installed to `/opt/homebrew/bin/tesseract` (Apple Silicon) or `/usr/local/bin/tesseract` (Intel)

## Usage Instructions

#### 1. Launch Chrome Browser
Run the following command in terminal:

Windows:
```bash
"C:\Program Files\Google\Chrome\Application\chrome.exe" --remote-debugging-port=9222 --user-data-dir="C:\chrome-captcha-profile"
```

macOS:
```bash
"/Applications/Google Chrome.app/Contents/MacOS/Google Chrome" --remote-debugging-port=9222 --user-data-dir="$HOME/chrome-captcha-profile"
```

Note:
- **Since Chrome 136, `--remote-debugging-port` is ignored when `--user-data-dir` points at Chrome's default profile directory.** Use a separate directory (e.g. `~/chrome-captcha-profile` / `C:\chrome-captcha-profile`) and sign in once inside that profile.
- Quit any Chrome already using that profile before running the command.
- If Chrome is installed in a different location, modify the path accordingly

Enter the Chrome browser, open the Melon Ticket - Global website, log in, and navigate to the ticket purchase popup page to ensure that the captcha image is displayed correctly.
   
![购票弹窗](https://github.com/lstrhsu/MyHost/blob/main/pics/melon_popup.png)

#### 2. Collect Captchas (collect_captcha.py)
Run the collection script:
```bash
python collect_captcha.py
```
The script will automatically:
- Connect to the opened Chrome browser
- Create saved_captcha folder (if it doesn't exist)
- Wait for user to press Enter to start collection
- Find the window that shows the captcha
- Automatically collect 200 captcha images (10 per batch, then a 30 s pause, because the site warns after ~12 rapid refreshes)
- Save images in the saved_captcha folder, numbering on from existing files instead of overwriting them

Options: `--count`, `--batch`, `--pause`, `--delay`, `--port`, `--out`, `--yes` (see `python collect_captcha.py -h`).

#### 3. Recognize Captchas (quick_ocr.py)
Run the recognition script:
```bash
python quick_ocr.py
```
The script will automatically:
- Check necessary directories and Tesseract installation
- Read images from saved_captcha
- Preprocess and perform OCR on each image
- Save original images to processed_captcha folder with recognition results as names

Options: `--input`, `--output`, `--tesseract` (see `python quick_ocr.py -h`).

## File Description

#### collect_captcha.py
- Function: Automatically collect captcha images
- Workflow:
  1. Connect to opened Chrome browser
  2. Wait for user confirmation to start collection
  3. Loop to collect captcha images
  4. Automatically click refresh button for new captchas
  5. Save images to saved_captcha folder

#### quick_ocr.py
- Function: Recognize captcha image content
- Workflow:
  1. Read images from saved_captcha
  2. Preprocess images (add white background, invert colors, remove 2-px noise lines)
  3. Use Tesseract-OCR for text recognition
  4. Save original images to processed_captcha folder with recognition results as names

## Important Notes

#### Environment Requirements:
- Python 3.10 or higher (required by Selenium 4.54)
- Chrome browser (tested with Chrome 158; Selenium Manager downloads a matching ChromeDriver automatically)
- Windows, macOS or Linux

#### Common Issues:
- If "Tesseract-OCR not found" appears, check installation path
- If unable to connect to Chrome, verify browser is properly launched
- If recognition rate is unsatisfactory, image preprocessing parameters may need adjustment

#### Folder Description:
- saved_captcha: Stores original captcha images
- processed_captcha: Stores processed images (named with recognized text)


## Running the Tests
```bash
pip install -r requirements-dev.txt
python -m pytest tests
```
The tests use synthetic images only; the end-to-end OCR test is skipped when Tesseract is not installed.

## Disclaimer
This tool is for educational and research purposes only. Users should comply with the website's terms of service and relevant laws and regulations. The authors are not responsible for any misuse or potential consequences of using this tool.

For issues or suggestions, please submit an Issue.
