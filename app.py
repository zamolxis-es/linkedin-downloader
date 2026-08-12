"""
Video Downloader — server local (Flask + yt-dlp).
Suporta LinkedIn, Facebook, Instagram si TikTok.

Pornire:  python app.py     (sau dublu-click pe start.bat)
Interfata: http://127.0.0.1:5005
"""

import os
import re
import sys
import uuid
import shutil
import tempfile
import threading
import webbrowser
import urllib.error
import urllib.parse
import urllib.request

from flask import Flask, jsonify, render_template, request, send_file

try:
    import yt_dlp
except ImportError:
    print("Lipseste yt-dlp. Ruleaza:  pip install -r requirements.txt")
    sys.exit(1)

app = Flask(__name__)

VERSION = "2.0"     # 2.0 = LinkedIn + Facebook + Instagram + TikTok
PORT = 5005
JOBS = {}           # job_id -> starea descarcarii
JOBS_LOCK = threading.Lock()
BASE_TMP = os.path.join(tempfile.gettempdir(), "video_downloader")
os.makedirs(BASE_TMP, exist_ok=True)

UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/125.0.0.0 Safari/537.36")


# ---------------------------------------------------------------- platforme

PLATFORMS = [
    {
        "id": "linkedin",
        "name": "LinkedIn",
        # domeniul principal + subdomenii de tara (ro.linkedin.com)
        "hosts": r"(?:[a-z0-9-]+\.)*linkedin\.com",
        "shorts": r"lnkd\.in",
        "needs_login_often": False,
        "hint": "Share → Copy link to post. Merg si linkurile scurte lnkd.in.",
    },
    {
        "id": "facebook",
        "name": "Facebook",
        "hosts": r"(?:www\.|m\.|web\.|mbasic\.)?facebook\.com|fb\.com",
        "shorts": r"fb\.watch",
        "needs_login_often": True,
        "hint": "Merg linkurile de reel, watch si share. Video-urile din grupuri "
                "private sau de la prieteni cer cookie-uri.",
    },
    {
        "id": "instagram",
        "name": "Instagram",
        "hosts": r"(?:www\.)?instagram\.com",
        "shorts": r"instagr\.am",
        "needs_login_often": True,
        "hint": "Reels, posturi si IGTV. Instagram limiteaza des accesul anonim — "
                "daca da eroare, bifeaza cookie-urile.",
    },
    {
        "id": "tiktok",
        "name": "TikTok",
        "hosts": r"(?:www\.|m\.)?tiktok\.com",
        "shorts": r"(?:vm|vt)\.tiktok\.com",
        "needs_login_often": False,
        "hint": "Merg si linkurile scurte vm.tiktok.com / vt.tiktok.com din aplicatie.",
    },
]

for _p in PLATFORMS:
    _p["_host_re"] = re.compile(rf"^https?://(?:{_p['hosts']})(?:[/?#]|$)", re.I)
    _p["_short_re"] = re.compile(rf"^https?://(?:{_p['shorts']})(?:[/?#]|$)", re.I)

# path-uri de tip /share/... care sunt de fapt redirectari catre linkul real
SHARE_PATH = re.compile(r"^https?://[^/]+/share(?:/|$)", re.I)


def detect_platform(url: str):
    """Intoarce platforma careia ii apartine URL-ul, sau None."""
    url = (url or "").strip()
    for p in PLATFORMS:
        if p["_host_re"].match(url) or p["_short_re"].match(url):
            return p
    return None


def is_short_link(url: str) -> bool:
    url = (url or "").strip()
    return any(p["_short_re"].match(url) for p in PLATFORMS)


def is_allowed_host(url: str) -> bool:
    return detect_platform(url) is not None


# ---------------------------------------------------------------- utilitare

def resolve_short_url(url: str) -> str:
    """Desface un link scurt (lnkd.in, fb.watch, vm.tiktok.com) sau unul de tip /share/.

    Urmarim redirectarile manual ca sa putem verifica la fiecare pas ca nu iesim
    din domeniile permise — altfel un link scurt ar putea trimite serverul oriunde.

    Pentru linkurile /share/ esecul nu e fatal: le lasam asa cum sunt, pentru ca
    yt-dlp stie de multe ori sa le rezolve singur.
    """
    url = (url or "").strip()
    short = is_short_link(url)
    share = bool(SHARE_PATH.match(url))
    if not (short or share):
        return url

    class NoRedirect(urllib.request.HTTPRedirectHandler):
        def redirect_request(self, *args, **kwargs):
            return None

    opener = urllib.request.build_opener(NoRedirect)
    current = url

    try:
        for _ in range(5):
            req = urllib.request.Request(current, method="GET",
                                         headers={"User-Agent": UA})
            try:
                with opener.open(req, timeout=15) as resp:
                    # 200 fara redirect: unele shortenere servesc un interstitiu
                    body = resp.read(200000).decode("utf-8", "ignore")
                    found = _first_allowed_url(body)
                    if found:
                        return found
                    if share:
                        return url          # lasam yt-dlp sa incerce
                    raise RuntimeError(
                        "Linkul scurt nu a dus la o pagina cunoscuta. Deschide-l in "
                        "browser si copiaza adresa reala din bara de adrese."
                    )
            except urllib.error.HTTPError as e:
                nxt = (e.headers.get("Location")
                       if e.code in (301, 302, 303, 307, 308) else None)
                if not nxt:
                    raise RuntimeError(f"Linkul n-a putut fi desfacut (HTTP {e.code}).")
                current = urllib.parse.urljoin(current, nxt)
                if not is_allowed_host(current):
                    raise RuntimeError(f"Linkul duce catre un site nesuportat: {current}")
                if not is_short_link(current):
                    return current          # am ajuns la adresa reala

        raise RuntimeError("Prea multe redirectari.")

    except RuntimeError:
        if share:
            return url
        raise
    except Exception as e:
        if share:
            return url
        raise RuntimeError(f"Nu am putut desface linkul: {e}")


def _first_allowed_url(html: str):
    """Prima adresa dintr-un domeniu permis care apare in HTML-ul unui interstitiu."""
    for m in re.finditer(r'https://[^\s"\'<>\\]+', html):
        candidate = m.group(0).replace("&amp;", "&")
        if is_allowed_host(candidate) and not is_short_link(candidate):
            return candidate
    return None


# parametri care sunt doar tracking — restul (ex. ?v=123 la Facebook) raman
TRACKING_PREFIXES = (
    "utm_", "trk", "originaltrackingid", "rcm", "lipi", "midtoken", "midsig",   # LinkedIn
    "mibextid", "extid", "ref", "refsrc", "__tn__", "__cft__",                  # Facebook
    "igsh", "igshid", "img_index", "hl",                                        # Instagram
    "is_from_webapp", "sender_device", "sender_web_id", "web_id", "_r", "_t",   # TikTok
    "fbclid", "gclid", "share_app_id", "share_link_id", "tt_from",
)


def normalize_url(url: str) -> str:
    """Taie parametrii de tracking lipiti de butoanele de share.

    Conteaza: extractoarele cer de multe ori ca URL-ul sa se termine imediat dupa
    id — cu ?utm_source=... cad pe extractorul generic, care doar ghiceste.
    """
    url = (url or "").strip()
    base, sep, query = url.partition("?")
    if not sep:
        return url
    keep = [p for p in query.split("&")
            if p and not p.split("=")[0].lower().startswith(TRACKING_PREFIXES)]
    return base + ("?" + "&".join(keep) if keep else "")


def safe_filename(name: str, fallback: str = "video") -> str:
    """Curata numele de caractere interzise in Windows si limiteaza lungimea."""
    name = re.sub(r'[<>:"/\\|?*\x00-\x1f]', "", name or "").strip().rstrip(".")
    name = re.sub(r"\s+", " ", name)
    return (name[:100].strip() or fallback)


def base_opts(use_cookies_from=None) -> dict:
    opts = {
        "quiet": True,
        "no_warnings": True,
        "noprogress": True,
        "http_headers": {"User-Agent": UA},
    }
    if use_cookies_from:
        opts["cookiesfrombrowser"] = (use_cookies_from,)
    return opts


def human_size(num) -> str:
    if not num:
        return ""
    for unit in ("B", "KB", "MB", "GB"):
        if num < 1024:
            return f"{num:.0f} {unit}" if unit == "B" else f"{num:.1f} {unit}"
        num /= 1024
    return f"{num:.1f} TB"


def has_ffmpeg() -> bool:
    return shutil.which("ffmpeg") is not None


def friendly_error(msg: str, platform, has_cookies: bool) -> str:
    """Traduce erorile yt-dlp in ceva actionabil."""
    low = msg.lower()
    name = platform["name"] if platform else "site"

    login_signals = ("login", "sign in", "log in", "cookies", "rate-limit",
                     "rate limit", "403", "401", "private", "empty media response")
    if any(s in low for s in login_signals) and not has_cookies:
        return (msg + f" — pare ca {name} cere autentificare pentru video-ul asta. "
                "Bifeaza 'Foloseste cookie-urile din' si alege browserul in care esti "
                "logat (inchide-l complet inainte).")
    if "unsupported url" in low or "unable to extract" in low:
        return (msg + " — verifica sa fie linkul direct catre video, nu catre profil "
                "sau feed.")
    if any(s in low for s in login_signals) and has_cookies:
        return (msg + " — cookie-urile n-au ajutat. Verifica ca esti logat in browserul "
                "ales si ca l-ai inchis complet inainte de a incerca.")
    return msg


# ---------------------------------------------------------------- endpoints

@app.route("/")
def index():
    return render_template(
        "index.html",
        ffmpeg=has_ffmpeg(),
        version=VERSION,
        platforms=[{"id": p["id"], "name": p["name"], "hint": p["hint"]}
                   for p in PLATFORMS],
    )


@app.post("/api/formats")
def api_formats():
    """Extrage metadatele video-ului si returneaza rezolutiile disponibile."""
    data = request.get_json(silent=True) or {}
    url = (data.get("url") or "").strip()
    cookies = data.get("cookies") or None

    if not url:
        return jsonify(error="Nu ai pus niciun link."), 400

    platform = detect_platform(url)
    if not platform:
        return jsonify(error="Linkul nu e de pe LinkedIn, Facebook, Instagram sau TikTok."), 400

    try:
        url = resolve_short_url(url)
    except RuntimeError as e:
        return jsonify(error=str(e)), 502

    url = normalize_url(url)
    platform = detect_platform(url) or platform   # fb.watch → facebook

    try:
        with yt_dlp.YoutubeDL(base_opts(cookies)) as ydl:
            info = ydl.extract_info(url, download=False)
    except yt_dlp.utils.DownloadError as e:
        return jsonify(error=friendly_error(str(e).replace("ERROR: ", ""),
                                            platform, bool(cookies))), 502
    except Exception as e:
        return jsonify(error=f"Nu am putut citi pagina: {e}"), 502

    # unele linkuri (profil, feed) intorc o playlista
    if info.get("_type") == "playlist":
        entries = [e for e in (info.get("entries") or []) if e]
        if not entries:
            return jsonify(error="Nu am gasit niciun video la linkul asta."), 404
        info = entries[0]

    seen, options = set(), []
    for f in info.get("formats") or []:
        if f.get("vcodec") in (None, "none"):
            continue                                  # doar audio
        height = f.get("height")
        label = f"{height}p" if height else (f.get("format_note") or f.get("format_id"))
        key = (height, f.get("ext"))
        if key in seen:
            continue
        seen.add(key)
        size = f.get("filesize") or f.get("filesize_approx")
        options.append({
            "format_id": f.get("format_id"),
            "label": label,
            "ext": f.get("ext") or "mp4",
            "height": height or 0,
            "needs_audio": f.get("acodec") in (None, "none"),
            "size": human_size(size),
        })

    options.sort(key=lambda o: o["height"], reverse=True)
    if not options:
        options = [{"format_id": "best", "label": "Calitate maxima", "ext": "mp4",
                    "height": 0, "needs_audio": False, "size": ""}]

    return jsonify(
        title=info.get("title") or f"Video {platform['name']}",
        uploader=info.get("uploader") or info.get("channel") or info.get("uploader_id") or "",
        duration=info.get("duration") or 0,
        thumbnail=info.get("thumbnail") or "",
        platform=platform["name"],
        resolved_url=url,
        formats=options,
    )


@app.post("/api/download")
def api_download():
    """Porneste descarcarea intr-un thread si intoarce un job_id de urmarit."""
    data = request.get_json(silent=True) or {}
    url = (data.get("url") or "").strip()
    format_id = (data.get("format_id") or "best").strip()
    needs_audio = bool(data.get("needs_audio"))
    title = safe_filename(data.get("title") or "")
    cookies = data.get("cookies") or None

    platform = detect_platform(url)
    if not platform:
        return jsonify(error="Link invalid."), 400
    try:
        url = normalize_url(resolve_short_url(url))
    except RuntimeError as e:
        return jsonify(error=str(e)), 502

    job_id = uuid.uuid4().hex
    workdir = os.path.join(BASE_TMP, job_id)
    os.makedirs(workdir, exist_ok=True)

    with JOBS_LOCK:
        JOBS[job_id] = {"status": "starting", "percent": 0, "speed": "",
                        "eta": "", "file": None, "name": None, "error": None}

    threading.Thread(
        target=_run_download,
        args=(job_id, url, format_id, needs_audio, title, workdir, cookies, platform),
        daemon=True,
    ).start()
    return jsonify(job_id=job_id)


def _run_download(job_id, url, format_id, needs_audio, title, workdir, cookies, platform):
    def hook(d):
        with JOBS_LOCK:
            job = JOBS.get(job_id)
            if not job:
                return
            if d["status"] == "downloading":
                total = d.get("total_bytes") or d.get("total_bytes_estimate") or 0
                done = d.get("downloaded_bytes") or 0
                job["status"] = "downloading"
                job["percent"] = round(done / total * 100, 1) if total else 0
                job["speed"] = human_size(d.get("speed")) + "/s" if d.get("speed") else ""
                eta = d.get("eta")
                job["eta"] = f"{int(eta)}s" if eta else ""
            elif d["status"] == "finished":
                job["status"] = "processing"
                job["percent"] = 100

    # daca formatul ales n-are audio, il combinam cu cea mai buna pista audio
    if format_id == "best":
        fmt = "best"
    elif needs_audio and has_ffmpeg():
        fmt = f"{format_id}+bestaudio/{format_id}"
    else:
        fmt = format_id

    opts = base_opts(cookies)
    opts.update({
        "format": fmt,
        "outtmpl": os.path.join(workdir, "%(title).80s.%(ext)s"),
        "progress_hooks": [hook],
        "merge_output_format": "mp4",
        "restrictfilenames": True,
        "overwrites": True,
    })

    try:
        with yt_dlp.YoutubeDL(opts) as ydl:
            ydl.extract_info(url, download=True)

        files = [f for f in os.listdir(workdir)
                 if os.path.isfile(os.path.join(workdir, f))]
        if not files:
            raise RuntimeError("Descarcarea s-a terminat, dar n-a rezultat niciun fisier.")

        # cel mai mare fisier = video-ul final, nu fragmentele ramase
        files.sort(key=lambda f: os.path.getsize(os.path.join(workdir, f)), reverse=True)
        path = os.path.join(workdir, files[0])
        ext = os.path.splitext(path)[1] or ".mp4"

        with JOBS_LOCK:
            JOBS[job_id].update(status="done", percent=100, file=path,
                                name=safe_filename(title) + ext)
    except Exception as e:
        with JOBS_LOCK:
            JOBS[job_id].update(
                status="error",
                error=friendly_error(str(e).replace("ERROR: ", ""), platform, bool(cookies)),
            )


@app.get("/api/progress/<job_id>")
def api_progress(job_id):
    with JOBS_LOCK:
        job = JOBS.get(job_id)
    if not job:
        return jsonify(error="Job inexistent."), 404
    return jsonify({k: v for k, v in job.items() if k != "file"})


@app.get("/api/file/<job_id>")
def api_file(job_id):
    with JOBS_LOCK:
        job = JOBS.get(job_id)
    if not job or job.get("status") != "done" or not job.get("file"):
        return jsonify(error="Fisierul nu e gata."), 404
    return send_file(job["file"], as_attachment=True, download_name=job["name"])


if __name__ == "__main__":
    url = f"http://127.0.0.1:{PORT}"
    print(f"\n  Video Downloader v{VERSION} — LinkedIn, Facebook, Instagram, TikTok")
    print(f"  Ruleaza pe {url}")
    print("  Inchide fereastra asta ca sa opresti serverul.\n")
    if not has_ffmpeg():
        print("  Nota: ffmpeg nu e instalat. Descarcarile merg, dar la unele\n"
              "  rezolutii mari video-ul si sunetul nu pot fi imbinate.\n")
    threading.Timer(1.2, lambda: webbrowser.open(url)).start()
    app.run(host="127.0.0.1", port=PORT, debug=False)
