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

# প্রতিটি ক্যাটাগরির ভেতরে ভিন্ন ভিন্ন ইউনিক সাব-টপিক যাতে কোনো পোস্ট একরকম না হয়
CATEGORY_ANGLES = {
    "Visa Info": [
        "Skilled Worker Visa Requirements and Processing Time",
        "Digital Nomad and Remote Work Visa Complete Guide",
        "Student Visa Financial Proof and Embassy Interview Tips",
        "Permanent Residency Pathways and Points System",
        "Tourist and Business Visa Document Checklist"
    ],
    "Jobs": [
        "Highest Paying Tech and Healthcare Jobs for Foreigners",
        "How to Get Sponsorship Jobs Without Local Experience",
        "Average Salary, Tax Rates, and Labor Laws Overview",
        "In-Demand Engineering and Skilled Trade Careers",
        "Remote Work Opportunities and Hiring Trends"
    ],
    "Education": [
        "Fully Funded Government and University Scholarships",
        "Top Tuition-Free or Low-Cost Public Universities",
        "Post-Study Work Permit Rules for International Students",
        "Best STEM and Business Master's Programs",
        "Part-Time Work Rules and Living Costs for Students"
    ],
    "News": [
        "Major Economic Policy and Inflation Updates",
        "New Immigration and Labor Market Reforms",
        "Foreign Investment and Trade Growth Report",
        "Infrastructure and Green Energy Developments"
    ],
    "ICT": [
        "Artificial Intelligence Startups and Tech Hub Growth",
        "Cybersecurity Laws and Digital Transformation Initiatives",
        "Software Engineer Salaries and Tech Visa Programs",
        "5G, Cloud Computing, and Semiconductor Investments"
    ],
    "Sports": [
        "Upcoming Major International Tournaments and Stadiums",
        "National League Growth and Sports Economy",
        "Top Athletes and Olympic Preparation Updates"
    ],
    "History": [
        "Turning Points in Modern Economic and Political History",
        "UNESCO World Heritage Sites and Architectural Marvels",
        "Cultural Evolution and Historical Trade Routes"
    ],
    "Travel Guide": [
        "Best Hidden Destinations Beyond Tourist Crowds",
        "Public Transport, Budget Planning, and Safety Tips",
        "Local Etiquette, Currency, and Seasonal Travel Guide"
    ]
}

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

def get_recent_post_titles(access_token):
    """ব্লগারের সর্বশেষ ৫০টি পোস্টের শিরোনাম সংগ্রহ করে যাতে ডুপ্লিকেট না হয়"""
    try:
        url = f"https://googleapis.com{BLOG_ID}/posts?maxResults=50&fields=items(title)"
        headers = {"Authorization": f"Bearer {access_token}"}
        req = urllib.request.Request(url, headers=headers, method="GET")
        with urllib.request.urlopen(req, timeout=30) as resp:
            res = json.loads(resp.read().decode("utf-8"))
            items = res.get("items", [])
            return [item["title"] for item in items if "title" in item]
    except Exception as e:
        print(f"Warning fetching history: {e}")
        return []

def generate_article_with_failover(prompt):
    models = ["gemini-2.5-flash", "gemini-2.0-flash"]
    for key in GEMINI_KEYS:
        for model in models:
            try:
                url = f"https://googleapis.com{model}:generateContent?key={key}"
                payload = json.dumps({
                    "contents": [{"parts": [{"text": prompt}]}],
                    "generationConfig": {
                        "temperature": 0.85,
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

def create_single_post(token, existing_titles, is_breaking=False):
    current_year = datetime.now().year
    avoid_list = "\n".join([f"- {t}" for t in existing_titles[-30:]]) if existing_titles else "None"

    if is_breaking:
        us_eu = [c for c in HIGH_RPM_COUNTRIES if c["continent"] in ["North America", "Europe"]]
        country_obj = random.choice(us_eu)
        country = country_obj["name"]
        continent = country_obj["continent"]
        labels = [country, "News", "Breaking News", continent]
        img_url = random.choice(CATEGORY_IMAGES["Breaking News"])
        prompt = f"""
