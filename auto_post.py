import os
import json
import random
import time
import urllib.request
import urllib.parse
from datetime import datetime

BLOG_ID = os.environ.get("BLOG_ID")
CLIENT_ID = os.environ.get("CLIENT_ID")
CLIENT_SECRET = os.environ.get("CLIENT_SECRET")
REFRESH_TOKEN = os.environ.get("REFRESH_TOKEN")
GEMINI_KEYS = [
    os.environ.get("GEMINI_KEY_1"),
    os.environ.get("GEMINI_KEY_2")
]
GEMINI_KEYS = [k for k in GEMINI_KEYS if k]

HIGH_RPM_COUNTRIES = [
    {"name": "United States", "continent": "North America"},
    {"name": "Canada", "continent": "North America"},
    {"name": "United Kingdom", "continent": "Europe"},
    {"name": "Germany", "continent": "Europe"},
    {"name": "Switzerland", "continent": "Europe"},
    {"name": "Norway", "continent": "Europe"},
    {"name": "Sweden", "continent": "Europe"},
    {"name": "Netherlands", "continent": "Europe"},
    {"name": "France", "continent": "Europe"},
    {"name": "Italy", "continent": "Europe"},
    {"name": "Spain", "continent": "Europe"},
    {"name": "Australia", "continent": "Oceania"},
    {"name": "New Zealand", "continent": "Oceania"},
    {"name": "Japan", "continent": "Asia"},
    {"name": "Singapore", "continent": "Asia"},
    {"name": "South Korea", "continent": "Asia"},
    {"name": "UAE", "continent": "Asia"},
    {"name": "Saudi Arabia", "continent": "Asia"}
]

CATEGORIES = [
    "Visa Info",
    "Jobs",
    "Education",
    "News",
    "ICT",
    "Sports",
    "History",
    "Travel Guide"
]

CATEGORY_IMAGES = {
    "Visa Info": [
        "https://unsplash.com",
        "https://unsplash.com",
        "https://unsplash.com"
    ],
    "Jobs": [
        "https://unsplash.com",
        "https://unsplash.com",
        "https://unsplash.com"
    ],
    "Education": [
        "https://unsplash.com",
        "https://unsplash.com",
        "https://unsplash.com"
    ],
    "News": [
        "https://unsplash.com",
        "https://unsplash.com"
    ],
    "ICT": [
        "https://unsplash.com",
        "https://unsplash.com",
        "https://unsplash.com"
    ],
    "Sports": [
        "https://unsplash.com",
        "https://unsplash.com"
    ],
    "History": [
        "https://unsplash.com",
        "https://unsplash.com"
    ],
    "Travel Guide": [
        "https://unsplash.com",
        "https://unsplash.com"
    ],
    "Breaking News": [
        "https://unsplash.com",
        "https://unsplash.com",
        "https://unsplash.com"
    ]
}

def get_blogger_access_token():
    url = "https://googleapis.com"
    data = urllib.parse.urlencode({
        "client_id": CLIENT_ID,
        "client_secret": CLIENT_SECRET,
        "refresh_token": REFRESH_TOKEN,
        "grant_type": "refresh_token"
    }).encode("utf-8")
    req = urllib.request.Request(url, data=data, method="POST")
    with urllib.request.urlopen(req, timeout=30) as resp:
        res = json.loads(resp.read().decode("utf-8"))
        return res["access_token"]

def generate_article_with_failover(prompt):
    models = ["gemini-2.5-flash", "gemini-2.0-flash"]
    for key in GEMINI_KEYS:
        for model in models:
            try:
                url = f"https://googleapis.com{model}:generateContent?key={key}"
                payload = json.dumps({
                    "contents": [{"parts": [{"text": prompt}]}],
                    "generationConfig": {
                        "temperature": 0.75,
                        "responseMimeType": "application/json"
                    }
                }).encode("utf-8")
                req = urllib.request.Request(url, data=payload, headers={"Content-Type": "application/json"}, method="POST")
                with urllib.request.urlopen(req, timeout=60) as resp:
                    result = json.loads(resp.read().decode("utf-8"))
                    text = result["candidates"][0]["content"]["parts"][0]["text"]
                    return text
            except Exception as e:
                print(f"Failover triggered ({model}): {e}")
                time.sleep(3)
    raise RuntimeError("All Gemini API keys and models failed.")

def publish_to_blogger(access_token, title, html_content, labels):
    url = f"https://googleapis.com{BLOG_ID}/posts/"
    payload = json.dumps({
        "kind": "blogger#post",
        "blog": {"id": BLOG_ID},
        "title": title,
        "content": html_content,
        "labels": labels
    }).encode("utf-8")
    headers = {
        "Authorization": f"Bearer {access_token}",
        "Content-Type": "application/json"
    }
    req = urllib.request.Request(url, data=payload, headers=headers, method="POST")
    with urllib.request.urlopen(req, timeout=30) as resp:
        res = json.loads(resp.read().decode("utf-8"))
        print(f"Successfully Published: {res.get('title')} | Labels: {labels}")

def create_single_post(is_breaking=False):
    current_year = datetime.now().year
    if is_breaking:
        us_eu = [c for c in HIGH_RPM_COUNTRIES if c["continent"] in ["North America", "Europe"]]
        country_obj = random.choice(us_eu)
        country = country_obj["name"]
        continent = country_obj["continent"]
        labels = [country, "News", "Breaking News", continent]
        img_url = random.choice(CATEGORY_IMAGES["Breaking News"])
        prompt = f"""
        You are a senior international journalist for WORA. Write a 100% original, copyright-free, engaging, high-CPM US-English trending news analysis article (700-800 words) focused on {country} ({continent}) in {current_year}.
        Topic: A major trending economic, technology, policy, labor market, or global development impacting {country} right now.
        Return strictly a valid JSON object with two keys: "title" and "html_body".
        Rules for "html_body":
        - Use clean HTML tags: <h2>, <h3>, <p>, <ul>, <li>, <strong>.
        - Do NOT include <html>, <head>, <body>, or markdown backticks.
        - Write completely original analysis in your own words to ensure zero plagiarism and full Google AdSense compliance.
        """
    else:
        country_obj = random.choice(HIGH_RPM_COUNTRIES)
        country = country_obj["name"]
        continent = country_obj["continent"]
        category = random.choice(CATEGORIES)
        labels = [country, category, continent]
        img_url = random.choice(CATEGORY_IMAGES.get(category, CATEGORY_IMAGES["News"]))
        prompt = f"""
        You are an expert global advisor for WORA. Write a 100% original, copyright-free, comprehensive US-English guide (750-850 words) specifically for {country} ({continent}) under the category "{category}" for {current_year}.
        Focus on high-RPM informational topics relevant to {country} (such as official visa requirements, high-demand career sectors, university scholarships, digital economy, or travel regulations).
        Return strictly a valid JSON object with two keys: "title" and "html_body".
        Rules for "html_body":
        - Use clean HTML tags: <h2>, <h3>, <p>, <ul>, <li>, <strong>.
        - Do NOT include <html>, <head>, <body>, or markdown backticks.
        - Include a brief informational disclaimer note at the end advising readers to check official {country} government portals.
        - Ensure 100% unique, plagiarism-free, AdSense-safe content.
        """

    raw_response = generate_article_with_failover(prompt)
    cleaned = raw_response.strip()
    if cleaned.startswith("```json"):
        cleaned = cleaned[7:]
    if cleaned.startswith("```"):
        cleaned = cleaned[3:]
    if cleaned.endswith("```"):
        cleaned = cleaned[:-3]

    article_data = json.loads(cleaned.strip())
    title = article_data["title"]
    body = article_data["html_body"]

    final_html = (
        f'<div style="margin-bottom:20px;text-align:center;">'
        f'<img src="{img_url}" alt="{title}" style="width:100%;max-height:430px;object-fit:cover;border-radius:10px;"/>'
        f'</div>\n{body}'
    )
    token = get_blogger_access_token()
    publish_to_blogger(token, title, final_html, labels)

if __name__ == "__main__":
    for i in range(4):
        try:
            breaking_flag = (i == 0)
            create_single_post(is_breaking=breaking_flag)
            time.sleep(15)
        except Exception as err:
