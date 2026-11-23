import os, json, random, time, urllib.request, urllib.parse
from datetime import datetime

BLOG_ID = os.environ.get("BLOG_ID")
CLIENT_ID = os.environ.get("CLIENT_ID")
CLIENT_SECRET = os.environ.get("CLIENT_SECRET")
REFRESH_TOKEN = os.environ.get("REFRESH_TOKEN")
KEYS = [k.strip() for k in [os.environ.get("GEMINI_KEY_1"), os.environ.get("GEMINI_KEY_2")] if k]

COUNTRIES = [
    ("United States", "North America"), ("Canada", "North America"),
    ("United Kingdom", "Europe"), ("Germany", "Europe"), ("Switzerland", "Europe"),
    ("Norway", "Europe"), ("Sweden", "Europe"), ("Netherlands", "Europe"),
    ("France", "Europe"), ("Italy", "Europe"), ("Spain", "Europe"),
    ("Australia", "Oceania"), ("New Zealand", "Oceania"),
    ("Japan", "Asia"), ("Singapore", "Asia"), ("South Korea", "Asia"),
    ("UAE", "Asia"), ("Saudi Arabia", "Asia")
]

ANGLES = {
    "Visa Info": ["Skilled Worker Visa Guide", "Digital Nomad Visa Rules", "Student Visa Checklist", "Permanent Residency Guide"],
    "Jobs": ["High Paying Tech & Health Jobs", "Visa Sponsorship Jobs Guide", "Salary & Labor Market Overview"],
    "Education": ["Fully Funded Scholarships", "Top Public Universities Guide", "Post-Study Work Permit Rules"],
    "News": ["Economic Policy & Market Update", "Immigration & Labor Reforms", "Trade & Investment Growth"],
    "ICT": ["AI Startups & Tech Growth", "Cybersecurity & Digital Economy", "Software Engineer Salaries"],
    "Sports": ["Major International Tournaments", "National League & Sports Economy"],
    "History": ["Modern Economic History", "UNESCO Heritage Sites Overview"],
    "Travel Guide": ["Hidden Destinations Guide", "Budget & Safe Travel Tips"]
}

IMAGES = {
    "Visa Info": "https://wikimedia.org",
    "Jobs": "https://wikimedia.org",
    "Education": "https://wikimedia.org",
    "News": "https://wikimedia.org",
    "ICT": "https://wikimedia.org",
    "Sports": "https://wikimedia.org",
    "History": "https://wikimedia.org",
    "Travel Guide": "https://wikimedia.org",
    "Breaking News": "https://wikimedia.org"
}

def get_token():
    host = "oauth2." + "googleapis." + "com"
    url = "https://" + host + "/token"
    data = urllib.parse.urlencode({
        "client_id": CLIENT_ID.strip(),
        "client_secret": CLIENT_SECRET.strip(),
        "refresh_token": REFRESH_TOKEN.strip(),
        "grant_type": "refresh_token"
    }).encode()
    req = urllib.request.Request(url, data=data, method="POST")
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.loads(r.read().decode())["access_token"]

def get_titles(token):
    try:
        b_host = "www." + "googleapis." + "com"
        api_url = f"https://{b_host}/blogger/v3/blogs/{BLOG_ID.strip()}/posts?maxResults=50&fields=items(title)"
        req = urllib.request.Request(api_url, headers={"Authorization": f"Bearer {token}"})
        with urllib.request.urlopen(req, timeout=30) as r:
            return [x["title"] for x in json.loads(r.read().decode()).get("items", []) if "title" in x]
    except Exception:
        return []

def get_available_models(key):
    """API Key-এর জন্য সক্রিয় মডেলগুলো অটোমেটিক খুঁজে বের করে"""
    g_host = "generativelanguage." + "googleapis." + "com"
    try:
        req = urllib.request.Request(f"https://{g_host}/v1beta/models?key={key}")
        with urllib.request.urlopen(req, timeout=20) as r:
            models = json.loads(r.read().decode()).get("models", [])
            valid = [m["name"].replace("models/", "") for m in models if "generateContent" in m.get("supportedGenerationMethods", []) and "flash" in m["name"]]
            if valid:
                return valid
    except Exception:
        pass
    return ["gemini-2.5-flash", "gemini-2.0-flash", "gemini-1.5-flash"]

def ask_ai(prompt):
    g_host = "generativelanguage." + "googleapis." + "com"
    for key in KEYS:
        models = get_available_models(key)
        for model in models:
            try:
                url = f"https://{g_host}/v1beta/models/{model}:generateContent?key={key}"
                body = json.dumps({
                    "contents": [{"parts": [{"text": prompt}]}],
                    "generationConfig": {"temperature": 0.85}
                }).encode()
                req = urllib.request.Request(url, data=body, headers={"Content-Type": "application/json"}, method="POST")
                with urllib.request.urlopen(req, timeout=60) as r:
                    res = json.loads(r.read().decode())
                    return res["candidates"][0]["content"]["parts"][0]["text"]
            except Exception as e:
                print(f"Failover ({model}): {e}")
                time.sleep(2)
    raise RuntimeError("All keys failed")

def publish(token, title, html, labels):
    b_host = "www." + "googleapis." + "com"
    body = json.dumps({"kind": "blogger#post", "blog": {"id": BLOG_ID.strip()}, "title": title, "content": html, "labels": labels}).encode()
    post_url = f"https://{b_host}/blogger/v3/blogs/{BLOG_ID.strip()}/posts/"
    req = urllib.request.Request(post_url, data=body, headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json"}, method="POST")
    with urllib.request.urlopen(req, timeout=30) as r:
        print("Published:", json.loads(r.read().decode()).get("title"), labels)

def make_post(token, old_titles, is_breaking):
    yr = datetime.now().year
    avoid = "; ".join(old_titles[-20:]) if old_titles else "None"
    if is_breaking:
        country, cont = random.choice([c for c in COUNTRIES if c[1] in ["North America", "Europe"]])
        labels = [country, "News", "Breaking News", cont]
        img = IMAGES["Breaking News"]
        prompt = f"Write a 100% original, copyright-free US-English trending news analysis (700 words) on {country} ({cont}) in {yr}. Avoid these titles: [{avoid}]. Return ONLY valid JSON with keys 'title' and 'html_body' using <h2>, <p>, <ul>, <li>, <strong>."
    else:
        country, cont = random.choice(COUNTRIES)
        cat = random.choice(list(ANGLES.keys()))
        angle = random.choice(ANGLES[cat])
        labels = [country, cat, cont]
        img = IMAGES[cat]
        prompt = f"Write a 100% original, copyright-free US-English guide (750 words) for {country} ({cont}) on '{cat}: {angle}' in {yr}. Avoid these titles: [{avoid}]. Return ONLY valid JSON with keys 'title' and 'html_body' using <h2>, <p>, <ul>, <li>, <strong>. Add an official portal disclaimer at the end."

    raw = ask_ai(prompt).strip()
    start = raw.find("{")
    end = raw.rfind("}") + 1
    data = json.loads(raw[start:end])
    title, html_body = data["title"], data["html_body"]
    if any(title.lower() == t.lower() for t in old_titles):
        return
    old_titles.append(title)
    full_html = f'<div style="margin-bottom:20px;text-align:center;"><img src="{img}" alt="{title}" style="width:100%;max-height:430px;object-fit:cover;border-radius:10px;"/></div>\n{html_body}'
    publish(token, title, full_html, labels)

if __name__ == "__main__":
    tk = get_token()
    ts = get_titles(tk)
    for i in range(4):
        try:
            make_post(tk, ts, i == 0)
            time.sleep(15)
        except Exception as e:
            print(f"Error post {i+1}: {e}")
