import requests
from bs4 import BeautifulSoup
from datetime import datetime
import json

BASE_URL = "https://www.technologyreview.com/"

def fetch_latest_ai_articles(count=5):
    url = f"{BASE_URL}search?q=AI"
    headers = {
        "User-Agent": "Mozilla/5.0 (compatible; AI-Scraper/1.0; +https://example.com/bot)"
    }
    response = requests.get(url, headers=headers)
    response.raise_for_status()
    soup = BeautifulSoup(response.text, "html.parser")
    articles = []
    for card in soup.select("article")[:count]:
        header = card.select_one("h3")
        if not header:
            continue
        title = header.get_text(strip=True)
        link = card.select_one("a")
        href = link["href"] if link and link.has_attr("href") else None
        if href and not href.startswith("http"):
            href = BASE_URL.rstrip("/") + "/" + href.lstrip("/")
        date_tag = card.select_one("time")
        if date_tag and date_tag.has_attr("datetime"):
            published = date_tag["datetime"]
        else:
            published = datetime.utcnow().isoformat()
        articles.append({"title": title, "url": href, "published": published})
    return articles

def save_to_json(articles, filename="ai_latest.json"):
    with open(filename, "w", encoding="utf-8") as f:
        json.dump(articles, f, ensure_ascii=False, indent=2)

if __name__ == "__main__":
    latest = fetch_latest_ai_articles()
    save_to_json(latest)
    print(f"Saved {len(latest)} articles to ai_latest.json")