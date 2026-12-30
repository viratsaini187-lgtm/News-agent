import os
from dataclasses import dataclass, field

try:
    from dotenv import load_dotenv
    load_dotenv()
except Exception:
    pass

ALLOWED_CATEGORIES = ["Finance","Education","Crime & Legal","Court Case","Politics","Tech & Science","Health","Sports","International","General"]

@dataclass
class Feed:
    name: str
    url: str

@dataclass
class Column:
    id: str
    title: str
    subtitle: str
    feeds: list = field(default_factory=list)

COLUMNS = [
    Column("up","UP News","Uttar Pradesh",[
        Feed("Google News UP","https://news.google.com/rss/search?q=Uttar+Pradesh+when:1d&hl=en-IN&gl=IN&ceid=IN:en"),
        Feed("Google News UP Cities","https://news.google.com/rss/search?q=(Lucknow+OR+Varanasi+OR+Noida+OR+Prayagraj+OR+Kanpur+OR+Agra+OR+Meerut)+when:1d&hl=en-IN&gl=IN&ceid=IN:en"),
        Feed("Times of India Lucknow","https://timesofindia.indiatimes.com/rssfeeds/-2128816011.cms"),
    ]),
    Column("uk","UK News","Uttarakhand",[
        Feed("Google News Uttarakhand","https://news.google.com/rss/search?q=Uttarakhand+when:1d&hl=en-IN&gl=IN&ceid=IN:en"),
        Feed("Google News UK Cities","https://news.google.com/rss/search?q=(Dehradun+OR+Nainital+OR+Haridwar+OR+Haldwani+OR+Rishikesh)+when:1d&hl=en-IN&gl=IN&ceid=IN:en"),
    ]),
    Column("national","National News","India",[
        Feed("The Hindu","https://www.thehindu.com/news/national/feeder/default.rss"),
        Feed("Indian Express","https://indianexpress.com/section/india/feed/"),
        Feed("Times of India","https://timesofindia.indiatimes.com/rssfeeds/-2128936835.cms"),
    ]),
    Column("sports","Sports News","Cricket, Football, Olympics & Major Tournaments",[
        Feed("ESPNcricinfo","https://www.espncricinfo.com/rss/content/story/feeds/0.xml"),
        Feed("BBC Sport","https://feeds.bbci.co.uk/sport/rss.xml"),
        Feed("The Hindu Sport","https://www.thehindu.com/sport/feeder/default.rss"),
    ]),
    Column("international","International News","Global",[
        Feed("BBC World","https://feeds.bbci.co.uk/news/world/rss.xml"),
        Feed("The Hindu World","https://www.thehindu.com/news/international/feeder/default.rss"),
        Feed("Google News World","https://news.google.com/rss/topics/CAAqJggKIiBDQkFTRWdvSUwyMHZNRGx1YlY4U0FtVnVHZ0pKVGlnQVAB?hl=en-IN&gl=IN&ceid=IN:en"),
    ]),
]

def env(name, default=""):
    return (os.environ.get(name) or default).strip()

PORT = int(env("PORT", "8000") or "8000")
GEMINI_API_KEY = env("GEMINI_API_KEY")
GEMINI_MODEL = env("GEMINI_MODEL", "gemini-2.5-flash")
CRON_SECRET = env("CRON_SECRET")
DATABASE_URL = env("DATABASE_URL")
LOOKBACK_HOURS = 24
MAX_CANDIDATES_PER_COLUMN = 28
MIN_STORIES_PER_COLUMN = 6
MAX_STORIES_PER_COLUMN = 10
IST = "Asia/Kolkata"
