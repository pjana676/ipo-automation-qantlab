import os, shutil
from pathlib import Path
from playwright.sync_api import sync_playwright
from datetime import datetime, date

USER_DATA_DIR = os.path.expanduser("./nasdaq-playwrite-profile")
class NasdaqScraper:
    def __init__(self):
        self.user_data_dir = USER_DATA_DIR
        self.p = None
        self.context = None
        self.page = None
        
    def _chromium_lunch_args(self):
        # ua = (
        #     "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        #     "AppleWebKit/537.36 (KHTML, like Gecko) "
        #     "Chrome/125.0.0.0 Safari/537.36"
        # )
        args = [
            "--disable-dev-shm-usage",
            "--no-first-run",
            "--no-default-browser-check",
            "--no-sandbox",
            "--disable-setuid-sandbox",
        ]
        exe = shutil.which("chrome") or shutil.which("chromium") or shutil.which("chromium-browser")
        if exe:
            return dict(
                user_data_dir=self.user_data_dir,
                executable_path=exe,
                headless=False,
                args=args
            )
        return dict(
            user_data_dir=self.user_data_dir,
            channel="chrome",
            headless=False,
            args=args
        )
        
    def start(self):
        Path(self.user_data_dir).mkdir(parents=True, exist_ok=True)
        if self.p is None:
            self.p = sync_playwright().start()
        if self.context is None:
            self.context = self.p.chromium.launch_persistent_context(**self._chromium_lunch_args())
        if self.page is None:
            self.page = self.context.new_page()
        
    def close_page(self):
        if self.page and not self.page.is_closed():
            self.page.close()
            self.page = None
    
    def parse_number(self, text):
        if text is None:
            return None
        try:
            t = (text.replace(",", "").replace(" ", "").replace("$", "").strip())
            if "%" in t:
                return float(t.replace("%", "")) / 100.0
            if "-" in t:
                parts = [x.strip() for x in t.split("-") if x.strip()]
                t = parts[-1] if parts else ""
            return float(t)
        except ValueError:
            return None

    def get_ipos(self):
        self.start()
        page = self.page
        
        url = "https://www.nasdaq.com/market-activity/ipos"

        page.goto(url, wait_until="load")
        page.wait_for_timeout(8000)
        ipos = []
        tables = page.locator("nsdq-table-sort").all()
        for table in tables:
            rows = table.locator('[data-testid="table-row"], tr[data-row], .table-row, tr').all()
            for row in rows:
                try:
                    cells = row.locator('td, [data-col], [role="cell"]').all()
                    ipo_info = {
                        "symbol": cells[0].inner_text().strip(),
                        "company": cells[1].inner_text().strip(),
                        "exchange": cells[2].inner_text().strip(),
                        "price_range": self.parse_number(cells[3].inner_text().strip()),
                        "shares": self.parse_number(cells[4].inner_text().strip()),
                        "ipo_date": cells[5].inner_text().strip(),
                        "deal_size": self.parse_number(cells[6].inner_text().strip()),
                    }
                    if not ipo_info["price_range"]:
                        continue
                    calculated_offer = ipo_info["shares"] * ipo_info["price_range"] if ipo_info["shares"] is not None and ipo_info["price_range"] is not None else 0
                    ipo_info["calculated_offer"] = calculated_offer
                    ipo_info["offer_amount"] = ipo_info["deal_size"] if ipo_info["deal_size"] >= 200_000_000 else calculated_offer
                    ipos.append(ipo_info)
                except Exception as e:
                    print(f"Error processing row: {e}")
        return ipos