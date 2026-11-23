import os, json, random, time, base64, urllib.request, urllib.parse
from datetime import datetime

BLOG_ID = os.environ.get("BLOG_ID", "").strip()
CLIENT_ID = os.environ.get("CLIENT_ID", "").strip()
CLIENT_SECRET = os.environ.get("CLIENT_SECRET", "").strip()
REFRESH_TOKEN = os.environ.get("REFRESH_TOKEN", "").strip()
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

def get_token():
    url = "".join(["https://", "oauth2", ".googleapis.com", "/token"])
    data = urllib.parse.urlencode({
        "client_id": CLIENT_ID, "client_secret": CLIENT_SECRET,
        "refresh_token": REFRESH_TOKEN, "grant_type": "refresh_token"
    }).encode()
    for attempt in range(3):
        try:
            req = urllib.request.Request(url, data=data, method="POST")
            with urllib.request.urlopen(req, timeout=25) as r:
                return json.loads(r.read().decode())["access_token"]
        except Exception as e:
            print(f"Token retry {attempt+1}: {e}", flush=True)
            time.sleep(5)
    raise RuntimeError("Failed to get token")

def get_titles(token):
    try:
        base = "".join(["https://", "www", ".googleapis.com", "/blogger/v3/blogs/"])
        api_url = f"{base}{BLOG_ID}/posts?maxResults=50&fields=items(title)"
        req = urllib.request.Request(api_url, headers={"Authorization": f"Bearer {token}"})
        with urllib.request.urlopen(req, timeout=20) as r:
            return [x["title"] for x in json.loads(r.read().decode()).get("items", []) if "title" in x]
    except Exception:
        return []

def fetch_real_image_base64(topic_query):
    try:
        clean_q = urllib.parse.quote(topic_query + " realistic editorial photography")
        p_base = "".join(["https://", "image.pollinations.ai", "/prompt/"])
        img_url = f"{p_base}{clean_q}?width=640&height=360&nologo=true&seed={random.randint(1,999)}"
        req = urllib.request.Request(img_url, headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(req, timeout=35) as r:
            b64 = base64.b64encode(r.read()).decode("utf-8")
            return f"data:image/jpeg;base64,{b64}"
    except Exception as e:
        print(f"Image fallback: {e}", flush=True)
        return ""

def ask_ai(prompt):
    g_base = "".join(["https://", "generativelanguage", ".", "googleapis", ".", "com", "/v1beta/models"])
    for key in KEYS:
        models = ["gemini-2.5-flash", "gemini-2.0-flash"]
        try:
            with urllib.request.urlopen(f"{g_base}?key={key}", timeout=15) as mr:
                m_list = json.loads(mr.read().decode()).get("models", [])
                found = [m["name"].split("/") for m in m_list if "generateContent" in m.get("supportedGenerationMethods", []) and "flash" in m["name"]]
                if found:
                    models = found[:3]
        except Exception:
            pass
        for model in models:
            try:
                url = f"{g_base}/{model}:generateContent?key={key}"
                body = json.dumps({"contents": [{"parts": [{"text": prompt}]}], "generationConfig": {"temperature": 0.85}}).encode()
                req = urllib.request.Request(url, data=body, headers={"Content-Type": "application/json"}, method="POST")
                with urllib.request.urlopen(req, timeout=40) as r:
                    res = json.loads(r.read().decode())
                    return res["candidates"]["content"]["parts"]["text"]
            except Exception as e:
                print(f"Failover ({model}): {e}", flush=True)
                time.sleep(2)
    raise RuntimeError("All keys failed")


def publish(token, title, html, labels):
    b_base = "".join(["https://", "www", ".googleapis.com", "/blogger/v3/blogs/"])
    body = json.dumps({"kind": "blogger#post", "blog": {"id": BLOG_ID}, "title": title, "content": html, "labels": labels}).encode()
    post_url = f"{b_base}{BLOG_ID}/posts/"
    req = urllib.request.Request(post_url, data=body, headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json"}, method="POST")
    with urllib.request.urlopen(req, timeout=30) as r:
        print("Published:", json.loads(r.read().decode()).get("title"), labels, flush=True)

def make_post(token, old_titles, is_breaking):
    yr = datetime.now().year
    avoid = "; ".join(old_titles[-20:]) if old_titles else "None"
    if is_breaking:
        us_eu = [c for c in COUNTRIES if c[1] in ("North America", "Europe")]
        country, cont = random.choice(us_eu)
        labels = [country, "News", "Breaking News", cont]
        img_topic = f"{country} city skyline economy news"
        prompt = f"Write a 100% original, copyright-free US-English trending news analysis (700 words) on {country} ({cont}) in {yr}. Avoid these titles: [{avoid}]. Return ONLY valid JSON with keys 'title' and 'html_body' using <h2>, <p>, <ul>, <li>, <strong>."
    else:
        country, cont = random.choice(COUNTRIES)
        cat = random.choice(list(ANGLES.keys()))
        angle = random.choice(ANGLES[cat])
        labels = [country, cat, cont]
        img_topic = f"{country} {cat} {angle}"
        prompt = f"Write a 100% original, copyright-free US-English guide (750 words) for {country} ({cont}) on '{cat}: {angle}' in {yr}. Avoid these titles: [{avoid}]. Return ONLY valid JSON with keys 'title' and 'html_body' using <h2>, <p>, <ul>, <li>, <strong>. Add an official portal disclaimer at the end."

    raw = ask_ai(prompt).strip()
    data = json.loads(raw[raw.find("{"):raw.rfind("}") + 1])
    title, html_body = data["title"], data["html_body"]
    if any(title.lower() == t.lower() for t in old_titles):
        return
    old_titles.append(title)
    
    img_data_uri = fetch_real_image_base64(img_topic)
    img_tag = f'<div style="margin-bottom:20px;text-align:center;"><img src="{img_data_uri}" alt="{title}" style="width:100%;max-height:430px;object-fit:cover;border-radius:10px;"/></div>\n' if img_data_uri else ""
    publish(token, title, img_tag + html_body, labels)

if __name__ == "__main__":
    print("Starting WORA Auto Poster...", flush=True)
    tk = get_token()
    ts = get_titles(tk)
    for i in range(4):
        try:
            make_post(tk, ts, i == 0)
            time.sleep(5)
        except Exception as e:
            print(f"Error post {i+1}: {e}", flush=True)
