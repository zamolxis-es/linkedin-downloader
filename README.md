# 🎥 Multi-Platform Video Downloader

A lightweight, self-hosted local Web application for downloading videos from **LinkedIn, Facebook, Instagram, and TikTok**. Powered by **Python (Flask)** and **yt-dlp**, featuring an intuitive modern Web UI and automated resolution selection.

---

## 📌 Overview

This tool allows users to easily download high-quality videos from popular social media platforms without relying on ad-heavy third-party websites. It handles link resolution, URL normalization, tracking parameter stripping, cookie-authenticated downloads for private/restricted posts, and real-time progress tracking.

---

## ✨ Features

- **Multi-Platform Support**: Works seamlessly with **LinkedIn**, **Facebook**, **Instagram**, and **TikTok**.
- **Short-Link & Redirect Resolution**: Automatically unwraps shortened URLs (`lnkd.in`, `fb.watch`, `instagr.am`, `vm.tiktok.com`, `vt.tiktok.com`, and `/share/` redirects) securely.
- **Tracking Parameter Sanitization**: Automatically strips tracking & analytics query parameters (`utm_*`, `igsh`, `mibextid`, `is_from_webapp`, `fbclid`, etc.) to ensure reliable extractor matching.
- **Multiple Resolution Options**: Displays all available resolutions (e.g., 1080p, 720p, 480p) with estimated file sizes.
- **Audio & Video Merging**: Integrates with `FFmpeg` to merge separate high-definition video and audio streams seamlessly.
- **Browser Cookie Authentication**: Supports passing cookies from popular browsers (**Chrome**, **Firefox**, **Edge**, **Brave**, **Opera**) to download private, restricted, or rate-limited videos (such as Facebook private group posts or Instagram login-gated content).
- **Real-Time Progress**: Interactive download progress bar showing live download speed, percentage, and estimated time remaining (ETA).
- **One-Click Launch**: Includes a convenient Windows batch launcher (`start.bat`) that automatically sets up a virtual environment and installs missing dependencies on first run.
- **One-Click Maintenance**: Includes an update script (`update-ytdlp.bat`) to quickly keep `yt-dlp` updated against upstream platform changes.

---

## 📁 Repository Structure

```
linkedin-downloader/
├── app.py              # Flask backend server & yt-dlp downloading logic
├── templates/
│   └── index.html      # Responsive frontend interface
├── requirements.txt    # Python dependencies (Flask, yt-dlp)
├── start.bat           # One-click Windows startup script (auto-creates .venv)
├── update-ytdlp.bat    # Script to update yt-dlp package
├── .gitignore          # Excludes virtual environments and temp files
└── README.md           # Project documentation
```

---

## 🚀 Getting Started

### Prerequisites

- **Python 3.8+** installed on your system.
- *(Optional but Recommended)* **FFmpeg** installed for high-definition video/audio merging:
  ```powershell
  winget install Gyan.FFmpeg
  ```

---

### Quick Start (Windows)

Simply double-click **`start.bat`** (or run `.\start.bat` in PowerShell / CMD).

On the first run, the script will:
1. Create a Python virtual environment (`.venv`).
2. Upgrade `pip` and install all required dependencies from `requirements.txt`.
3. Start the Flask local web server on `http://127.0.0.1:5005`.
4. Automatically open your default Web browser to the application page.

---

### Manual Start

```bash
# 1. Create a virtual environment
python -m venv .venv

# 2. Activate the virtual environment
# Windows (PowerShell):
.venv\Scripts\Activate.ps1
# Linux/macOS:
source .venv/bin/activate

# 3. Install dependencies
pip install -r requirements.txt

# 4. Launch the application
python app.py
```

Open your browser and navigate to `http://127.0.0.1:5005`.

---

## 🔗 Supported Platforms & Link Formats

| Platform | Supported URL Formats |
|---|---|
| **LinkedIn** | `linkedin.com/posts/...`, `linkedin.com/feed/update/...`, shortened `lnkd.in/...` |
| **Facebook** | `facebook.com/reel/...`, `facebook.com/watch/?v=...`, `facebook.com/share/v/...`, `fb.watch/...` |
| **Instagram** | `instagram.com/reel/...`, `instagram.com/p/...`, `instagram.com/tv/...`, `instagr.am/...` |
| **TikTok** | `tiktok.com/@user/video/...`, shortened `vm.tiktok.com/...`, `vt.tiktok.com/...` |

---

## 🔐 Handling Private / Restricted Videos (Browser Cookies)

For content requiring authentication (such as private Facebook groups, restricted accounts, or Instagram rate-limited media):

1. Log in to the target platform in your preferred web browser.
2. **Close the browser completely** (Windows locks cookie database files when the browser is active).
3. Check the **"Use cookies from"** option in the web UI and select your browser.
4. Paste the URL and proceed with extraction and download.

---

## 🛠️ Troubleshooting & Maintenance

- **Extraction Errors**: Social media platforms regularly update their video delivery mechanisms. Run `update-ytdlp.bat` (or `pip install --upgrade yt-dlp`) to update `yt-dlp` to the latest version.
- **Port 5005 in Use**: If another instance is running, close it or edit `PORT = 5005` in `app.py`.
- **"Could not copy cookies"**: Ensure the selected browser is completely closed before starting the download.

---

## 📜 Disclaimer & License

This project is intended for personal use and backup of your own content or publicly available media where you have permission to download. It does not bypass DRM or paid paywalls. Always respect content creators' copyrights and platform terms of service.
