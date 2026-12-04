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

# মাল্টি-API কী (একটি ফেইল করলে পরেরটি কাজ করবে)
GEMINI_API_KEY = os.environ.get("GEMINI_API_KEY")
GROQ_API_KEY = os.environ.get("GROQ_API_KEY")
OPENROUTER_API_KEY = os.environ.get("OPENROUTER_API_KEY")

HISTORY_FILE = "posted_history.json"

# আপনার ব্লগের কোড অনুযায়ী দেশ ও টপিক লিস্ট
COUNTRIES = [
    "USA", "UK", "Canada", "Australia", "Germany", "Japan", "South Korea", 
    "Saudi Arabia", "UAE", "Qatar", "Kuwait", "Oman", "Malaysia", "Singapore", 
    "Italy", "France", "Spain", "Sweden", "Norway", "New Zealand", "India", "Bangladesh"
]

TOPICS = ["Visa Guide", "Jobs & Work", "Education", "Latest News", "Travel", "Economy"]

# হাই-আরপিএম গ্লোবাল নিউজ ও ইনফরমেশন RSS ফিডস
RSS_FEEDS = [
    {"url": "https://bbci.co.uk", "topic": "Latest News"},
    {"url": "https://cnbc.com", "topic": "Economy"},
    {"url": "https://schengenvisainfo.com", "topic": "Visa Guide"},
    {"url": "https://icef.com", "topic": "Education"},
    {"url": "https://travelandleisure.com", "topic": "Travel"},
    {"url": "https://aljazeera.com", "topic": "Latest News"}
]

# ================= হেল্পার ফাংশন =================
def load_history():
    if os.path.exists(HISTORY_FILE):
        with open(HISTORY_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    return []

def save_history(history):
    # ফাইল যেন বেশি বড় না হয় তাই সর্বশেষ ১০০০ রেকর্ড রাখা হবে
    with open(HISTORY_FILE, "w", encoding="utf-8") as f:
        json.dump(history[-1000:], f, indent=2)

def get_hash(text):
    return hashlib.md5(text.strip().lower().encode("utf-8")).hexdigest()

def detect_country(text):
    text_lower = text.lower()
    for c in COUNTRIES:
        if c.lower() in text_lower:
            return c
    if "united states" in text_lower or "american" in text_lower:
        return "USA"
    if "united kingdom" in text_lower or "british" in text_lower:
        return "UK"
    if "emirates" in text_lower or "dubai" in text_lower:
        return "UAE"
    return "USA" # ডিফল্ট হাই-আরপিএম দেশ

# ================= মাল্টি-API এআই জেনারেটর (ফলব্যাকসহ) =================
def generate_human_article(raw_title, raw_summary, country, topic):
    prompt = f"""
    Write an engaging, informative, and deeply researched news/guide article based on this update:
    Headline: {raw_title}
    Details: {raw_summary}
    Target Country: {country}
    Category: {topic}

    STRICT WRITING RULES (To bypass AI detectors and maximize AdSense RPM):
    1. Write like a seasoned human journalist. Vary sentence lengths (mix short punchy sentences with longer descriptive ones).
    2. NEVER use typical AI buzzwords like: "delve", "tapestry", "testament", "crucial", "moreover", "furthermore", "in conclusion", "game-changer", "realm", "landscape".
    3. Use active voice, natural transitions, and practical insights for international readers, expats, students, or travelers.
    4. Format strictly in clean HTML using <h2>, <h3>, <p>, and <ul><li> tags. Do NOT include <html>, <body>, or markdown ```html tags.
    5. First line MUST be a catchy, high-CTR SEO title wrapped in <TITLE>...</TITLE> tags.
    6. Length: 550 to 750 words.
    """

    # ১. প্রথম চেষ্টা: Google Gemini API
    if GEMINI_API_KEY:
        try:
            url = f"https://googleapis.com{GEMINI_API_KEY}"
            res = requests.post(url, json={"contents": [{"parts": [{"text": prompt}]}]}, timeout=30)
            if res.status_code == 200:
                print("✅ Generated using Gemini API")
                return res.json()["candidates"][0]["content"]["parts"][0]["text"]
            else:
                print(f"⚠️ Gemini API Error ({res.status_code}), switching to fallback...")
        except Exception as e:
            print(f"⚠️ Gemini Exception: {e}, switching to fallback...")

    # ২. দ্বিতীয় চেষ্টা (ফলব্যাক ১): Groq API (Llama 3.3 70B)
    if GROQ_API_KEY:
        try:
            url = "https://groq.com"
            headers = {"Authorization": f"Bearer {GROQ_API_KEY}", "Content-Type": "application/json"}
            payload = {
                "model": "llama-3.3-70b-versatile",
                "messages": [{"role": "user", "content": prompt}],
                "temperature": 0.8
            }
            res = requests.post(url, headers=headers, json=payload, timeout=30)
            if res.status_code == 200:
                print("✅ Generated using Groq API (Fallback 1)")
                return res.json()["choices"][0]["message"]["content"]
            else:
                print(f"⚠️ Groq API Error ({res.status_code}), switching to fallback 2...")
        except Exception as e:
            print(f"⚠️ Groq Exception: {e}, switching to fallback 2...")

    # ৩. তৃতীয় চেষ্টা (ফলব্যাক ২): OpenRouter API
    if OPENROUTER_API_KEY:
        try:
            url = "https://openrouter.ai"
            headers = {"Authorization": f"Bearer {OPENROUTER_API_KEY}", "Content-Type": "application/json"}
            payload = {
                "model": "meta-llama/llama-3.1-8b-instruct:free",
                "messages": [{"role": "user", "content": prompt}]
            }
            res = requests.post(url, headers=headers, json=payload, timeout=30)
            if res.status_code == 200:
                print("✅ Generated using OpenRouter API (Fallback 2)")
                return res.json()["choices"][0]["message"]["content"]
        except Exception as e:
            print(f"❌ OpenRouter Exception: {e}")

    return None

# ================= ব্লগারে পাবলিশ ফাংশন =================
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
        "labels": labels # যেমন: ["USA", "Visa Guide"]
    }
    post = service.posts().insert(blogId=BLOG_ID, body=body, isDraft=False).execute()
    print(f"🚀 Published: {title} | Labels: {labels} | URL: {post.get('url')}")

# ================= মেইন এক্সিকিউশন =================
def main():
    history = load_history()
    service = get_blogger_service()
    
    # প্রতি রানে র‍্যান্ডমলি ২ থেকে ৩টি পোস্ট করবে (দিনে ৬ বার রান হলে ১৫-১৮টি পোস্ট হবে)
    posts_to_make = random.choice([2, 3, 2, 3, 4]) 
    print(f"🎯 Target posts for this run: {posts_to_make}")

    random.shuffle(RSS_FEEDS)
    published_count = 0

    for feed_info in RSS_FEEDS:
        if published_count >= posts_to_make:
            break
            
        feed = feedparser.parse(feed_info["url"])
        for entry in feed.entries[:6]:
            if published_count >= posts_to_make:
                break

            title_hash = get_hash(entry.title)
            if title_hash in history:
                continue

            summary = BeautifulSoup(entry.get("summary", entry.title), "html.parser").get_text()
            country = detect_country(entry.title + " " + summary)
            topic = feed_info["topic"]

            # কন্টেন্টে যদি জবস বা ইকোনমি সংক্রান্ত শব্দ থাকে তবে টপিক আপডেট
            lower_text = (entry.title + " " + summary).lower()
            if any(w in lower_text for w in ["job", "hiring", "work permit", "salary", "worker"]):
                topic = "Jobs & Work"
            elif any(w in lower_text for w in ["visa", "immigration", "passport", "border"]):
                topic = "Visa Guide"

            raw_output = generate_human_article(entry.title, summary, country, topic)
            if not raw_output:
                continue

            # টাইটেল ও বডি আলাদা করা
            if "<TITLE>" in raw_output and "</TITLE>" in raw_output:
                final_title = raw_output.split("<TITLE>")[1].split("</TITLE>")[0].strip()
                final_body = raw_output.split("</TITLE>")[1].strip()
            else:
                final_title = entry.title
                final_body = raw_output

            # আপনার ব্লগের কোড অনুযায়ী লেবেল সেট করা (Country এবং Topic)
            labels = [country, topic]

            try:
                publish_to_blogger(service, final_title, final_body, labels)
                history.append(title_hash)
                save_history(history)
                published_count += 1
                
                # মানুষের মতো আচরণ করতে দুই পোস্টের মাঝে র‍্যান্ডম বিরতি (৩০-৯০ সেকেন্ড)
                if published_count < posts_to_make:
                    sleep_time = random.randint(30, 90)
                    print(f"⏳ Waiting {sleep_time} seconds before next post...")
                    time.sleep(sleep_time)
            except Exception as e:
                print(f"❌ Blogger Publish Error: {e}")

if __name__ == "__main__":
    main()
