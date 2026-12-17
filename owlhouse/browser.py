from playwright.sync_api import sync_playwright
from .storage import PROFILE_DIR

class BrowserManager:
    def __init__(self):
        self.playwright = None
        self.contexts = {}

    def open_profile(self, account_id, url):
        if not url:
            raise RuntimeError("Chưa cấu hình URL Web cho tài khoản.")
        if self.playwright is None:
            self.playwright = sync_playwright().start()
        key=str(account_id)
        if key in self.contexts:
            try:
                pages=self.contexts[key].pages
                if pages:
                    pages[0].bring_to_front()
                    pages[0].goto(url)
                    return
            except Exception:
                try: self.contexts[key].close()
                except Exception: pass
                self.contexts.pop(key,None)
        profile=str(PROFILE_DIR / key)
        launch_args=dict(user_data_dir=profile, headless=False, viewport={"width":1440,"height":900})
        # Prefer Edge/Chrome already installed on Windows so the end user need not
        # download a separate browser runtime. Fall back to Playwright Chromium.
        try:
            context=self.playwright.chromium.launch_persistent_context(channel="msedge", **launch_args)
        except Exception:
            try:
                context=self.playwright.chromium.launch_persistent_context(channel="chrome", **launch_args)
            except Exception:
                context=self.playwright.chromium.launch_persistent_context(**launch_args)
        page=context.pages[0] if context.pages else context.new_page()
        page.goto(url, wait_until="domcontentloaded")
        self.contexts[key]=context

    def close_all(self):
        for c in list(self.contexts.values()):
            try: c.close()
            except Exception: pass
        self.contexts.clear()
        if self.playwright:
            try: self.playwright.stop()
            except Exception: pass
            self.playwright=None
