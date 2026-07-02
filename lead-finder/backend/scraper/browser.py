import os
import re
import subprocess
import sys
import threading
from contextlib import contextmanager
from typing import Iterator

from selenium import webdriver
from selenium.webdriver.chrome.service import Service as ChromeService

try:
    from webdriver_manager.chrome import ChromeDriverManager
except Exception:  # pragma: no cover - falls back to Selenium Manager
    ChromeDriverManager = None

_CHROME_PATHS = (
    os.path.expandvars(r"%ProgramFiles%\Google\Chrome\Application\chrome.exe"),
    os.path.expandvars(r"%ProgramFiles(x86)%\Google\Chrome\Application\chrome.exe"),
    os.path.expandvars(r"%LocalAppData%\Google\Chrome\Application\chrome.exe"),
)

_active_drivers: dict[str, webdriver.Chrome] = {}
_job_context = threading.local()
_cached_driver_path: str | None = None


def bind_job_browser(job_id: str) -> None:
    _job_context.job_id = job_id


def unbind_job_browser() -> None:
    _job_context.job_id = None


def _current_job_id() -> str | None:
    return getattr(_job_context, "job_id", None)


def current_job_id() -> str | None:
    return _current_job_id()


def close_driver(driver: webdriver.Chrome | None) -> None:
    """Quit Selenium Chrome and stop the chromedriver service process."""
    if driver is None:
        return
    service = getattr(driver, "service", None)
    try:
        driver.quit()
    except Exception:
        pass
    try:
        if service:
            service.stop()
    except Exception:
        pass
    try:
        proc = getattr(service, "process", None)
        if proc is not None and proc.poll() is None:
            proc.kill()
    except Exception:
        pass


def cleanup_job_browser(job_id: str | None) -> None:
    """Force-close Chrome started for a search/crawl job."""
    if not job_id:
        return
    driver = _active_drivers.pop(job_id, None)
    close_driver(driver)


@contextmanager
def chrome_session(
    *,
    interactive: bool = False,
    visible_only: bool = False,
) -> Iterator[webdriver.Chrome]:
    """Open Chrome for a scraper job and always close it when done."""
    job_id = _current_job_id()
    driver: webdriver.Chrome | None = None
    try:
        driver = _launch_chrome(interactive=interactive, visible_only=visible_only)
        if job_id:
            _active_drivers[job_id] = driver
        yield driver
    finally:
        close_driver(driver)
        if job_id:
            _active_drivers.pop(job_id, None)


def _chrome_version_from_registry() -> str | None:
    if sys.platform != "win32":
        return None
    try:
        import winreg
    except ImportError:
        return None

    for hive, subkey in (
        (winreg.HKEY_CURRENT_USER, r"Software\Google\Chrome\BLBeacon"),
        (winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\Google\Chrome\BLBeacon"),
        (winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\WOW6432Node\Google\Chrome\BLBeacon"),
    ):
        try:
            with winreg.OpenKey(hive, subkey) as key:
                version, _ = winreg.QueryValueEx(key, "version")
                if version:
                    return str(version)
        except OSError:
            continue
    return None


def _detect_chrome_version() -> str | None:
    version = _chrome_version_from_registry()
    if version:
        return version

    for path in _CHROME_PATHS:
        if not os.path.isfile(path):
            continue
        try:
            result = subprocess.run(
                [path, "--version"],
                capture_output=True,
                text=True,
                timeout=15,
                creationflags=subprocess.CREATE_NO_WINDOW if sys.platform == "win32" else 0,
            )
            output = (result.stdout or "") + (result.stderr or "")
            match = re.search(r"(\d+\.\d+\.\d+\.\d+)", output)
            if match:
                return match.group(1)
        except Exception:
            continue
    return None


def _find_chrome_binary() -> str | None:
    for path in _CHROME_PATHS:
        if os.path.isfile(path):
            return path
    return None


def _build_options(headless_mode: str | None, set_binary: bool) -> webdriver.ChromeOptions:
    opts = webdriver.ChromeOptions()
    if headless_mode == "new":
        opts.add_argument("--headless=new")
    elif headless_mode == "old":
        opts.add_argument("--headless")

    opts.add_argument(
        "user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/131.0.0.0 Safari/537.36"
    )
    opts.add_argument("--no-sandbox")
    opts.add_argument("--disable-gpu")
    opts.add_argument("--disable-dev-shm-usage")
    opts.add_argument("--disable-software-rasterizer")
    opts.add_argument("--remote-allow-origins=*")
    opts.add_argument("--window-size=1366,900")
    opts.add_argument("--disable-blink-features=AutomationControlled")
    opts.add_experimental_option("excludeSwitches", ["enable-automation"])
    opts.add_experimental_option("useAutomationExtension", False)
    opts.add_argument("--lang=en-IN")

    if set_binary:
        binary = _find_chrome_binary()
        if binary:
            opts.binary_location = binary
    return opts


def _apply_stealth(driver: webdriver.Chrome) -> None:
    try:
        driver.execute_cdp_cmd(
            "Page.addScriptToEvaluateOnNewDocument",
            {
                "source": (
                    'Object.defineProperty(navigator, "webdriver", {get: () => undefined});'
                    "window.chrome = {runtime: {}};"
                )
            },
        )
    except Exception:
        pass


def _resolve_chromedriver() -> str | None:
    """Fetch a ChromeDriver path via webdriver-manager.

    Some antivirus/EDR software blocks Selenium's bundled selenium-manager.exe
    from running, so resolve the driver ourselves instead of relying on it.
    """
    global _cached_driver_path
    if _cached_driver_path and os.path.isfile(_cached_driver_path):
        return _cached_driver_path
    if ChromeDriverManager is None:
        return None
    try:
        _cached_driver_path = ChromeDriverManager().install()
        return _cached_driver_path
    except Exception:
        return None


def _start_driver(
    opts: webdriver.ChromeOptions,
    hide_window: bool = False,
) -> webdriver.Chrome:
    driver_path = _resolve_chromedriver()
    service = ChromeService(executable_path=driver_path) if driver_path else ChromeService()
    if hide_window and sys.platform == "win32":
        service.creation_flags = subprocess.CREATE_NO_WINDOW
    return webdriver.Chrome(service=service, options=opts)


def _launch_chrome(
    *,
    interactive: bool = False,
    visible_only: bool = False,
) -> webdriver.Chrome:
    if not _find_chrome_binary():
        raise RuntimeError(
            "Google Chrome is not installed. "
            "Install Chrome from https://www.google.com/chrome/ and try again."
        )

    chrome_version = _detect_chrome_version()
    errors: list[str] = []

    if visible_only:
        attempts: list[tuple[str, str | None, bool, bool]] = [
            ("visible window", None, True, False),
        ]
    elif interactive:
        attempts = [
            ("headless=old", "old", True, False),
            ("headless=new", "new", True, False),
            ("visible window", None, True, False),
        ]
    else:
        attempts = [
            ("headless=new", "new", True, True),
            ("headless=old", "old", True, True),
            ("visible window", None, True, False),
            ("headless=new (auto binary)", "new", False, True),
        ]

    for label, headless, set_binary, hide_window in attempts:
        try:
            opts = _build_options(headless, set_binary)
            driver = _start_driver(opts, hide_window=hide_window)
            _apply_stealth(driver)
            driver.set_page_load_timeout(60)
            driver.get("about:blank")
            return driver
        except Exception as exc:
            msg = str(exc).splitlines()[0] if str(exc) else type(exc).__name__
            errors.append(f"{label}: {msg}")

    hint = f" Detected Chrome {chrome_version}." if chrome_version else ""
    raise RuntimeError(
        "Could not start Chrome."
        + hint
        + " Update Google Chrome to the latest version and restart the backend."
        + f" Details: {' | '.join(errors[:4])}"
    )


def create_chrome_driver(
    *,
    interactive: bool = False,
    visible_only: bool = False,
) -> webdriver.Chrome:
    """Start Chrome for scrapers. Prefer chrome_session() for auto cleanup."""
    driver = _launch_chrome(interactive=interactive, visible_only=visible_only)
    job_id = _current_job_id()
    if job_id:
        close_driver(_active_drivers.get(job_id))
        _active_drivers[job_id] = driver
    return driver
