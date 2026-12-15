"""Map a newsletter brief to a bounded set of public publisher feeds."""
import re

CRYPTO = [
    "https://bitcoinmagazine.com/feed",
    "https://cointelegraph.com/rss",
    "https://decrypt.co/feed",
    "https://www.coindesk.com/arc/outboundfeeds/rss/",
]
GENERAL = [
    "https://feeds.bbci.co.uk/news/world/rss.xml",
    "https://www.theguardian.com/world/rss",
    "https://feeds.bbci.co.uk/news/rss.xml",
    "https://www.theguardian.com/international/rss",
]
SECTIONS = [
    (r"crypto\w*|bitcoin|btc|ethereum|blockchain|stablecoins?|defi|altcoins?|web3", CRYPTO),
    (r"sports?|cricket|football|soccer|tennis|nba|f1|formula one|premier league|basketball|ipl", [
        "https://feeds.bbci.co.uk/sport/rss.xml",
        "https://www.theguardian.com/sport/rss",
        "https://feeds.bbci.co.uk/sport/football/rss.xml",
        "https://www.espncricinfo.com/rss/content/story/feeds/0.xml",
        "https://feeds.bbci.co.uk/sport/cricket/rss.xml",
    ]),
    (r"stocks?|business|econom\w*|financ\w*|markets?|investment\w*|banking", [
        "https://feeds.bbci.co.uk/news/business/rss.xml",
        "https://www.theguardian.com/business/rss",
        "https://www.cnbc.com/id/100003114/device/rss/rss.html",
    ]),
    (r"science|health|space|climate|energy|environment|nasa|medicine|research", [
        "https://www.sciencedaily.com/rss/all.xml",
        "https://www.theguardian.com/environment/rss",
        "https://www.nasa.gov/feed/",
        "https://feeds.bbci.co.uk/news/health/rss.xml",
        "https://feeds.bbci.co.uk/news/science_and_environment/rss.xml",
    ]),
    (r"tech\w*|software|startup\w*|apple|google|gaming|gadgets?|cyber\w*|programming", [
        "https://techcrunch.com/feed/",
        "https://feeds.arstechnica.com/arstechnica/index",
        "https://feeds.bbci.co.uk/news/technology/rss.xml",
        "https://www.theverge.com/rss/index.xml",
    ]),
    (r"india\w*|bollywood|delhi|mumbai", [
        "https://indianexpress.com/feed/",
        "https://timesofindia.indiatimes.com/rssfeedstopstories.cms",
        "https://www.thehindu.com/news/national/feeder/default.rss",
    ]),
    (r"entertainment|movies?|films?|music|hollywood|cinema", [
        "https://variety.com/feed/",
        "https://www.theguardian.com/film/rss",
        "https://www.theguardian.com/music/rss",
    ]),
]


def select_feeds(state, ai_feeds):
    brief = " ".join([state["goal"], state["topic"], *state["terms"]]).lower()
    feeds = []
    for keywords, urls in SECTIONS:
        if re.search(r"\b(?:" + keywords + r")\b", brief):
            feeds.extend(urls)
    if re.search(r"\b(ai|agents?|agentic|artificial intelligence|llms?|machine learning)\b", brief):
        feeds.extend(ai_feeds)
    if len(feeds) < 8:
        feeds.extend(GENERAL)
    return list(dict.fromkeys(feeds))[:12]


def search_urls(topic, terms):
    """Search the open news index for any brief, including unfamiliar topics."""
    from urllib.parse import urlencode

    def phrase(text):
        return " ".join(re.findall(r"[\w+#-]+", text, re.UNICODE))[:90]

    queries = [phrase(topic)]
    keywords = [phrase(term) for term in terms[:4] if phrase(term)]
    if keywords:
        queries.append(" OR ".join(f'"{key}"' for key in keywords))
    return ["https://news.google.com/rss/search?" + urlencode({
        "q": query + " when:7d", "hl": "en-US", "gl": "US", "ceid": "US:en"
    }) for query in dict.fromkeys(queries) if query]
