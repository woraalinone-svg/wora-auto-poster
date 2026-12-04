import os
import json
import time
import random
import hashlib
import feedparser
import requests
from bs4 import BeautifulSoup
from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build

# ================= কনফিগারেশন =================
BLOG_ID = os.environ.get("BLOGGER_BLOG_ID")
CLIENT_ID = os.environ.get("BLOGGER_CLIENT_ID")
CLIENT_SECRET = os.environ.get("BLOGGER_CLIENT_SECRET")
REFRESH_TOKEN = os.environ.get("BLOGGER_REFRESH_TOKEN")

GEMINI_API_KEY = os.environ.get("GEMINI_API_KEY")
GROQ_API_KEY = os.environ.get("GROQ_API_KEY")
OPENROUTER_API_KEY = os.environ.get("OPENROUTER_API_KEY")

HISTORY_FILE = "posted_history.json"

COUNTRIES = [
    "USA", "UK", "Canada", "Australia", "Germany", "Japan", "South Korea", 
    "Saudi Arabia", "UAE", "Qatar", "Kuwait", "Oman", "Malaysia", "Singapore", 
    "Italy", "France", "Spain", "Sweden", "Norway", "New Zealand", "India", "Bangladesh"
]

# পূর্ণাঙ্গ XML RSS ফিড পাথ
RSS_FEEDS = [
    {"url": "https://bbci.co.uk", "topic": "Latest News"},
    {"url": "https://cnbc.com", "topic": "Economy"},
    {"url": "https://schengenvisainfo.com", "topic": "Visa Guide"},
    {"url": "https://icef.com", "topic": "Education"},
    {"url": "https://travelandleisure.com", "topic": "Travel"},
    {"url": "https://aljazeera.com", "topic": "Latest News"}
]

def load_history():
    if os.path.exists(HISTORY_FILE):
        try:
            with open(HISTORY_FILE, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            return []
    return []

def save_history(history):
    with open(HISTORY_FILE, "w", encoding="utf-8") as f:
        json.dump(history[-1000:], f, indent=2)

def get_hash(text):
    return hashlib.md5(text.strip().lower().encode("utf-8")).hexdigest()

def detect_country(text):
    text_lower = text.lower()
    for c in COUNTRIES:
        if c.lower() in text_lower:
            return c
    if "united states" in text_lower or "american" in text_lower or "us " in text_lower:
        return "USA"
    if "united kingdom" in text_lower or "british" in text_lower or "britain" in text_lower:
        return "UK"
    if "emirates" in text_lower or "dubai" in text_lower:
        return "UAE"
    return "USA"

def generate_human_article(raw_title, raw_summary, country, topic):
    prompt = f"""
    Write an engaging, informative, and well-researched news/guide article based on this update:
    Headline: {raw_title}
    Details: {raw_summary}
    Target Country: {country}
    Category: {topic}

    STRICT WRITING RULES:
    1. Write like a seasoned human journalist. Vary sentence lengths (mix short punchy sentences with longer descriptive ones).
    2. NEVER use typical AI buzzwords like: "delve", "tapestry", "testament", "crucial", "moreover", "furthermore", "in conclusion", "game-changer", "realm", "landscape".
    3. Use active voice, natural transitions, and practical insights for global readers, expats, students, or travelers.
    4. Format strictly in clean HTML using <h2>, <h3>, <p>, and <ul><li> tags. Do NOT include <html>, <body>, or markdown code blocks.
    5. First line MUST be a catchy, high-CTR SEO title wrapped in <TITLE>...</TITLE> tags.
    6. Length: 550 to 750 words.
    """

    # ১. Google Gemini API (পূর্ণাঙ্গ এন্ডপয়েন্ট)
    if GEMINI_API_KEY:
        try:
            gemini_url = "https://googleapis.com"
            res = requests.post(
                gemini_url,
                params={"key": GEMINI_API_KEY},
                json={"contents": [{"parts": [{"text": prompt}]}]},
                timeout=35
            )
            if res.status_code == 200:
                print("✅ Generated using Gemini API")
                return res.json()["candidates"][0]["content"]["parts"][0]["text"]
            else:
                print(f"⚠️ Gemini Error ({res.status_code}): {res.text}, trying Groq...")
        except Exception as e:
            print(f"⚠️ Gemini Exception: {e}, trying Groq...")

    # ২. Groq API (Fallback 1 - পূর্ণাঙ্গ এন্ডপয়েন্ট)
    if GROQ_API_KEY:
        try:
            groq_url = "https://groq.com"
            headers = {"Authorization": f"Bearer {GROQ_API_KEY}", "Content-Type": "application/json"}
            payload = {
                "model": "llama-3.3-70b-versatile",
                "messages": [{"role": "user", "content": prompt}],
                "temperature": 0.8
            }
            res = requests.post(groq_url, headers=headers, json=payload, timeout=35)
            if res.status_code == 200:
                print("✅ Generated using Groq API")
                return res.json()["choices"][0]["message"]["content"]
            else:
                print(f"⚠️ Groq Error ({res.status_code}), trying OpenRouter...")
        except Exception as e:
            print(f"⚠️ Groq Exception: {e}, trying OpenRouter...")

    # ৩. OpenRouter API (Fallback 2 - পূর্ণাঙ্গ এন্ডপয়েন্ট)
    if OPENROUTER_API_KEY:
        try:
            or_url = "https://openrouter.ai"
            headers = {"Authorization": f"Bearer {OPENROUTER_API_KEY}", "Content-Type": "application/json"}
            payload = {
                "model": "meta-llama/llama-3.1-8b-instruct:free",
                "messages": [{"role": "user", "content": prompt}]
            }
            res = requests.post(or_url, headers=headers, json=payload, timeout=35)
            if res.status_code == 200:
                print("✅ Generated using OpenRouter API")
                return res.json()["choices"][0]["message"]["content"]
            else:
                print(f"❌ OpenRouter Error ({res.status_code}): {res.text}")
        except Exception as e:
            print(f"❌ OpenRouter Exception: {e}")

    return None

def get_blogger_service():
    creds = Credentials(
        token=None,
        refresh_token=REFRESH_TOKEN,
        token_uri="https://googleapis.com",
        client_id=CLIENT_ID,
        client_secret=CLIENT_SECRET
    )
    return build("blogger", "v3", credentials=creds)

def publish_to_blogger(service, title, content, labels):
    body = {
        "kind": "blogger#post",
        "blog": {"id": BLOG_ID},
        "title": title,
        "content": content,
        "labels": labels
    }
    post = service.posts().insert(blogId=BLOG_ID, body=body, isDraft=False).execute()
    print(f"🚀 Published: {title} | Labels: {labels}")

def main():
    history = load_history()
    service = get_blogger_service()
    
    posts_to_make = random.choice([2, 3, 3, 4]) 
    print(f"🎯 Target posts for this run: {posts_to_make}")

    random.shuffle(RSS_FEEDS)
    published_count = 0

    for feed_info in RSS_FEEDS:
        if published_count >= posts_to_make:
            break
            
        print(f"📡 Fetching feed: {feed_info['url']}")
        feed = feedparser.parse(feed_info["url"])
        print(f"📰 Found {len(feed.entries)} entries")

        for entry in feed.entries[:6]:
            if published_count >= posts_to_make:
                break

            title_hash = get_hash(entry.title)
            if title_hash in history:
                continue

            summary = BeautifulSoup(entry.get("summary", entry.title), "html.parser").get_text()
            country = detect_country(entry.title + " " + summary)
            topic = feed_info["topic"]

            lower_text = (entry.title + " " + summary).lower()
            if any(w in lower_text for w in ["job", "hiring", "work permit", "salary", "worker"]):
                topic = "Jobs & Work"
            elif any(w in lower_text for w in ["visa", "immigration", "passport", "border"]):
                topic = "Visa Guide"

            raw_output = generate_human_article(entry.title, summary, country, topic)
            if not raw_output:
                continue

            if "<TITLE>" in raw_output and "</TITLE>" in raw_output:
                final_title = raw_output.split("<TITLE>")[1].split("</TITLE>")[0].strip()
                final_body = raw_output.split("</TITLE>")[1].strip()
            else:
                final_title = entry.title
                final_body = raw_output

            labels = [country, topic]

            try:
                publish_to_blogger(service, final_title, final_body, labels)
                history.append(title_hash)
                save_history(history)
                published_count += 1
                
                if published_count < posts_to_make:
                    sleep_time = random.randint(25, 60)
                    time.sleep(sleep_time)
            except Exception as e:
                print(f"❌ Blogger Publish Error: {e}")

if __name__ == "__main__":
    main()
