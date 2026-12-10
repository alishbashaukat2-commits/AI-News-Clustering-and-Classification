import feedparser
import requests
import csv
import os
import time
from bs4 import BeautifulSoup

# ===================== SETTINGS =====================
TARGET_ARTICLES = 70000
MAX_PAGES_PER_FEED = 2000
DELAY_SECONDS = 1.0
OUTPUT_FILE = "articles.csv"

# Resume par kitne pages peeche se shuru karna hai (safety ke liye)
RESUME_BACK_PAGES = 2

# True = jab website block kare to Playwright (browser) use karo
USE_PLAYWRIGHT_FALLBACK = True
# True = browser nazar aayega, False = background mein chalega
SHOW_BROWSER = False

# True = 70,000 poore hone tak baar baar feeds dobara check karo
KEEP_RUNNING = False
WAIT_MINUTES_BETWEEN_ROUNDS = 60

# Internet band ho to har kitne second baad dobara check kare
INTERNET_RETRY_SECONDS = 10

# (feed link, pagination chalani hai ya nahi)
# True  = WordPress type site, purane pages (?paged=2, 3 ...) bhi milte hain
# False = sirf latest articles milte hain
FEEDS = [
    # ---------- Pagination wali (zyada articles) ----------
    ("https://techcrunch.com/feed/", True),
    ("https://thenextweb.com/feed", True),
    ("https://9to5mac.com/feed/", True),
    ("https://9to5google.com/feed/", True),
    ("https://www.androidauthority.com/feed/", True),
    ("https://www.smashingmagazine.com/feed/", True),
    ("https://propakistani.pk/feed/", True),
    ("https://tribune.com.pk/feed/", True),
    ("https://www.omgubuntu.co.uk/feed", True),
    ("https://venturebeat.com/feed/", True),
    ("https://readwrite.com/feed/", True),
    ("https://hackaday.com/feed/", True),
    ("https://www.artificialintelligence-news.com/feed/", True),
    ("https://machinelearningmastery.com/feed/", True),
    ("https://www.kdnuggets.com/feed", True),
    ("https://syncedreview.com/feed/", True),
    ("https://variety.com/feed/", True),
    ("https://deadline.com/feed/", True),
    ("https://www.hollywoodreporter.com/feed/", True),
    ("https://www.rollingstone.com/feed/", True),
    ("https://www.billboard.com/feed/", True),

    # ---------- World News ----------
    ("http://feeds.bbci.co.uk/news/rss.xml", False),
    ("http://feeds.bbci.co.uk/news/world/rss.xml", False),
    ("http://feeds.bbci.co.uk/news/business/rss.xml", False),
    ("http://feeds.bbci.co.uk/news/technology/rss.xml", False),
    ("http://feeds.bbci.co.uk/news/science_and_environment/rss.xml", False),
    ("http://feeds.bbci.co.uk/news/health/rss.xml", False),
    ("http://feeds.bbci.co.uk/sport/rss.xml", False),
    ("https://www.theguardian.com/world/rss", False),
    ("https://www.theguardian.com/uk/business/rss", False),
    ("https://www.theguardian.com/technology/rss", False),
    ("https://www.theguardian.com/science/rss", False),
    ("https://www.theguardian.com/sport/rss", False),
    ("https://www.theguardian.com/culture/rss", False),
    ("https://rss.nytimes.com/services/xml/rss/nyt/HomePage.xml", False),
    ("https://rss.nytimes.com/services/xml/rss/nyt/World.xml", False),
    ("https://rss.nytimes.com/services/xml/rss/nyt/Business.xml", False),
    ("https://rss.nytimes.com/services/xml/rss/nyt/Technology.xml", False),
    ("https://rss.nytimes.com/services/xml/rss/nyt/Science.xml", False),
    ("https://rss.nytimes.com/services/xml/rss/nyt/Health.xml", False),
    ("https://rss.nytimes.com/services/xml/rss/nyt/Sports.xml", False),
    ("https://www.aljazeera.com/xml/rss/all.xml", False),
    ("https://feeds.npr.org/1001/rss.xml", False),
    ("https://feeds.npr.org/1019/rss.xml", False),
    ("https://feeds.npr.org/1007/rss.xml", False),
    ("https://www.cbsnews.com/latest/rss/main", False),
    ("https://abcnews.go.com/abcnews/topstories", False),
    ("https://feeds.skynews.com/feeds/rss/home.xml", False),
    ("https://feeds.skynews.com/feeds/rss/world.xml", False),
    ("https://feeds.skynews.com/feeds/rss/technology.xml", False),
    ("https://www.independent.co.uk/news/world/rss", False),
    ("https://www.washingtonpost.com/arcio/rss/category/world/", False),
    ("https://moxie.foxnews.com/google-publisher/latest.xml", False),
    ("https://www.france24.com/en/rss", False),
    ("https://rss.dw.com/rdf/rss-en-all", False),

    # ---------- Pakistan / South Asia ----------
    ("https://www.dawn.com/feeds/home", False),
    ("https://www.dawn.com/feeds/latest-news", False),
    ("https://www.dawn.com/feeds/business", False),
    ("https://www.dawn.com/feeds/sport", False),
    ("https://www.thenews.com.pk/rss/1/1", False),
    ("https://www.geo.tv/rss/1/1", False),
    ("https://www.thehindu.com/news/feeder/default.rss", False),
    ("https://www.thehindu.com/sport/feeder/default.rss", False),
    ("https://timesofindia.indiatimes.com/rssfeedstopstories.cms", False),
    ("https://feeds.feedburner.com/ndtvnews-top-stories", False),

    # ---------- Technology ----------
    ("https://www.theverge.com/rss/index.xml", False),
    ("https://www.wired.com/feed/rss", False),
    ("https://feeds.arstechnica.com/arstechnica/index", False),
    ("https://www.engadget.com/rss.xml", False),
    ("https://www.zdnet.com/news/rss.xml", False),
    ("https://www.cnet.com/rss/news/", False),
    ("https://gizmodo.com/rss", False),
    ("https://mashable.com/feeds/rss/all", False),
    ("https://www.technologyreview.com/feed/", False),
    ("https://www.tomshardware.com/feeds/all", False),
    ("https://news.ycombinator.com/rss", False),
    ("https://www.reddit.com/r/technology/.rss", False),

    # ---------- AI / Data Science ----------
    ("https://towardsdatascience.com/feed", False),
    ("https://blog.google/technology/ai/rss/", False),
    ("https://openai.com/news/rss.xml", False),

    # ---------- Business / Finance ----------
    ("https://www.forbes.com/business/feed/", False),
    ("https://fortune.com/feed/", False),
    ("https://www.cnbc.com/id/100003114/device/rss/rss.html", False),
    ("https://www.cnbc.com/id/10001147/device/rss/rss.html", False),
    ("https://feeds.marketwatch.com/marketwatch/topstories/", False),
    ("https://www.economist.com/finance-and-economics/rss.xml", False),
    ("https://www.investing.com/rss/news.rss", False),
    ("https://seekingalpha.com/feed.xml", False),

    # ---------- Science / Health ----------
    ("https://www.sciencedaily.com/rss/all.xml", False),
    ("https://www.sciencedaily.com/rss/top/science.xml", False),
    ("https://www.sciencedaily.com/rss/top/health.xml", False),
    ("https://www.sciencedaily.com/rss/top/technology.xml", False),
    ("https://www.nature.com/nature.rss", False),
    ("https://www.newscientist.com/feed/home/", False),
    ("https://www.livescience.com/feeds/all", False),
    ("https://www.space.com/feeds/all", False),
    ("https://phys.org/rss-feed/", False),
    ("https://www.medicalnewstoday.com/rss/", False),
    ("https://www.who.int/rss-feeds/news-english.xml", False),

    # ---------- Sports ----------
    ("https://www.espn.com/espn/rss/news", False),
    ("https://www.espncricinfo.com/rss/content/story/feeds/0.xml", False),
    ("https://www.skysports.com/rss/12040", False),
]
# =====================================================

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
                  "(KHTML, like Gecko) Chrome/120.0 Safari/537.36"
}

COLUMNS = [
    "title", "author", "published", "updated", "summary",
    "categories", "link", "guid", "source", "feed_url"
]

# Ye status codes ka matlab hai website ne rok diya, browser try karo
BLOCK_CODES = (401, 403, 429, 503)


# ===================== INTERNET CHECK =====================
def is_internet_up():
    """Check karta hai ke internet chal raha hai ya nahi."""
    for test_url in ("https://www.google.com", "https://www.cloudflare.com"):
        try:
            requests.get(test_url, timeout=6)
            return True
        except requests.RequestException:
            continue
    return False


def wait_for_internet():
    """Internet band ho to wapas aane tak intezar karta hai."""
    if is_internet_up():
        return
    print("  [Internet band hai. Wapas aane ka intezar kar rahe hain...]")
    while not is_internet_up():
        time.sleep(INTERNET_RETRY_SECONDS)
    print("  [Internet wapas aa gaya, aage barh rahe hain]")
# ==========================================================


# ===================== PLAYWRIGHT (browser) =====================
class BrowserFetcher:
    """Browser sirf tab kholta hai jab zaroorat pare."""

    def __init__(self):
        self.pw = None
        self.browser = None
        self.context = None
        self.page = None
        self.failed_to_start = False

    def _start(self):
        if self.page or self.failed_to_start:
            return
        try:
            from playwright.sync_api import sync_playwright
            self.pw = sync_playwright().start()
            self.browser = self.pw.chromium.launch(headless=not SHOW_BROWSER)
            self.context = self.browser.new_context(
                user_agent=HEADERS["User-Agent"],
                locale="en-US",
            )
            self.page = self.context.new_page()
            print("  [Browser start ho gaya]")
        except Exception as e:
            self.failed_to_start = True
            print(f"  [Playwright start nahi hua: {e}]")
            print("  [Check karo: pip install playwright  aur  playwright install chromium]")

    def get(self, url):
        """Browser se feed ka raw content (bytes) wapas deta hai."""
        self._start()
        if not self.page:
            return None
        try:
            response = self.page.goto(url, wait_until="domcontentloaded", timeout=45000)
            if response is None or response.status >= 400:
                return None
            time.sleep(1.5)  # Cloudflare jaisi check ke liye thora wait
            return response.body()
        except Exception as e:
            print(f"  [Browser error: {str(e)[:80]}]")
            return None

    def close(self):
        try:
            if self.browser:
                self.browser.close()
            if self.pw:
                self.pw.stop()
        except Exception:
            pass


browser = BrowserFetcher()
# ================================================================


def clean_html(text):
    """HTML tags hata kar saaf text banata hai."""
    if not text:
        return ""
    soup = BeautifulSoup(text, "html.parser")
    return " ".join(soup.get_text(separator=" ").split())


def parse_entry(entry, feed_url, source):
    """Ek article se saare features nikalta hai."""
    categories = ", ".join(
        t.get("term", "") for t in entry.get("tags", []) if t.get("term")
    )
    summary = entry.get("summary", "")
    if not summary and entry.get("content"):
        summary = entry.content[0].get("value", "")

    author = entry.get("author", "")
    if not author and entry.get("authors"):
        author = ", ".join(a.get("name", "") for a in entry.authors if a.get("name"))

    return {
        "title": clean_html(entry.get("title", "")),
        "author": author,
        "published": entry.get("published", ""),
        "updated": entry.get("updated", ""),
        "summary": clean_html(summary),
        "categories": categories,
        "link": entry.get("link", ""),
        "guid": entry.get("id", ""),
        "source": source,
        "feed_url": feed_url,
    }


def fetch_page(url):
    """
    Pehle requests se try karta hai.
    Block ho jaye to Playwright se try karta hai.
    Internet band ho to wapas aane tak ruk jata hai.
    Kuch na mile to None deta hai.
    """
    need_browser = False
    attempts = 0

    while attempts < 2:
        wait_for_internet()
        try:
            r = requests.get(url, headers=HEADERS, timeout=20)
        except requests.RequestException:
            # Agar internet band tha to ye koshish gina nahi jayegi
            if not is_internet_up():
                continue
            attempts += 1
            time.sleep(2 * attempts)
            continue

        if r.status_code == 200:
            parsed = feedparser.parse(r.content)
            if parsed.entries:
                return parsed
            # 200 aaya lekin articles nahi: shayad block page ya pagination khatam
            need_browser = True
            break
        if r.status_code in BLOCK_CODES:
            need_browser = True
            break
        if r.status_code in (400, 404, 410):
            return None
        attempts += 1
        time.sleep(2 * attempts)
    else:
        need_browser = True

    if need_browser and USE_PLAYWRIGHT_FALLBACK:
        print("  Website ne rok diya, Playwright se try kar rahe hain...")
        for _ in range(2):
            wait_for_internet()
            content = browser.get(url)
            if content:
                parsed = feedparser.parse(content)
                if parsed.entries:
                    return parsed
                break
            if is_internet_up():
                break  # internet theek hai, matlab wakai page nahi mila
    return None


def load_existing():
    """
    CSV se pehle se saved links aur har feed ke articles ki ginti padhta hai.
    Isi se resume hota hai (progress.json ki zaroorat nahi).
    """
    links = set()
    counts = {}
    if os.path.exists(OUTPUT_FILE):
        with open(OUTPUT_FILE, "r", encoding="utf-8-sig", newline="") as f:
            for row in csv.DictReader(f):
                links.add(row.get("link", ""))
                fu = row.get("feed_url", "")
                counts[fu] = counts.get(fu, 0) + 1
    return links, counts


def save_to_disk(f):
    """Data zabardasti disk par likhta hai (shut down se bhi safe)."""
    f.flush()
    try:
        os.fsync(f.fileno())
    except OSError:
        pass


def run_one_round(writer, f, seen_links, counts, stats, round_no):
    """Saari feeds ek baar check karta hai."""
    for feed_url, paginate in FEEDS:
        if stats["total"] >= TARGET_ARTICLES:
            break

        print(f"\nFeed: {feed_url}")

        start_page = 1
        first_parsed = None

        if not paginate:
            max_pages = 1
        elif round_no > 1:
            # Dusre round mein sirf naye articles ke liye pehle 3 pages
            max_pages = 3
        else:
            max_pages = MAX_PAGES_PER_FEED
            saved = counts.get(feed_url, 0)
            if saved > 0:
                # Page 1 se pata karo ke ek page mein kitne articles hote hain
                first_parsed = fetch_page(feed_url)
                if first_parsed and first_parsed.entries:
                    per_page = len(first_parsed.entries)
                    start_page = max(1, saved // per_page + 1 - RESUME_BACK_PAGES)
                    if start_page > 1:
                        print(f"  {saved} articles pehle se saved hain. "
                              f"Page {start_page} se aage shuru kar rahe hain")

        no_new_in_row = 0
        feed_total = 0

        for page in range(start_page, max_pages + 1):
            if stats["total"] >= TARGET_ARTICLES:
                break

            sep = "&" if "?" in feed_url else "?"
            url = feed_url if page == 1 else f"{feed_url}{sep}paged={page}"

            if page == 1 and first_parsed is not None and first_parsed.entries:
                parsed = first_parsed
            else:
                parsed = fetch_page(url)

            if parsed is None or not parsed.entries:
                if paginate:
                    print(f"  Page {page}: khatam ya nahi mila, is feed ko mukammal samjha.")
                else:
                    print("  Ye feed nahi chali, skip.")
                break

            source = parsed.feed.get("title", feed_url)
            new_count = 0
            for entry in parsed.entries:
                data = parse_entry(entry, feed_url, source)
                if not data["link"] or data["link"] in seen_links:
                    continue
                seen_links.add(data["link"])
                writer.writerow(data)
                stats["total"] += 1
                new_count += 1
                feed_total += 1
                if stats["total"] >= TARGET_ARTICLES:
                    break

            save_to_disk(f)

            if paginate:
                print(f"  Page {page}: {new_count} naye | Total: {stats['total']}")
                # Resume ke shuru ke pages duplicate ho sakte hain, unhe ginti mein nahi lena
                if new_count == 0 and page > start_page + RESUME_BACK_PAGES:
                    no_new_in_row += 1
                    if no_new_in_row >= 2:
                        print("  Naye articles nahi mil rahe, is feed ko mukammal samjha.")
                        break
                elif new_count > 0:
                    no_new_in_row = 0
                time.sleep(DELAY_SECONDS)

        if not paginate:
            print(f"  {feed_total} naye articles | Total: {stats['total']}")
            time.sleep(DELAY_SECONDS)


def main():
    seen_links, counts = load_existing()
    stats = {"total": len(seen_links)}
    print(f"Pehle se saved articles: {stats['total']}")

    file_exists = os.path.exists(OUTPUT_FILE)
    f = open(OUTPUT_FILE, "a", encoding="utf-8-sig", newline="")
    writer = csv.DictWriter(f, fieldnames=COLUMNS)
    if not file_exists:
        writer.writeheader()
        save_to_disk(f)

    try:
        round_no = 1
        while True:
            print(f"\n========== Round {round_no} ==========")
            run_one_round(writer, f, seen_links, counts, stats, round_no)

            if stats["total"] >= TARGET_ARTICLES:
                print("\nTarget poora ho gaya!")
                break
            if not KEEP_RUNNING:
                break

            print(f"\nTotal abhi {stats['total']}. "
                  f"{WAIT_MINUTES_BETWEEN_ROUNDS} minute baad dobara check karenge...")
            time.sleep(WAIT_MINUTES_BETWEEN_ROUNDS * 60)
            round_no += 1

    except KeyboardInterrupt:
        print("\nRok diya gaya. Data save hai, dobara chalao to wahin se aage barhega.")
    finally:
        save_to_disk(f)
        f.close()
        browser.close()

    print(f"\nKhatam! Total articles: {len(seen_links)} | File: {OUTPUT_FILE}")


if __name__ == "__main__":
    main()