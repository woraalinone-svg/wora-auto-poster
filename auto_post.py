import os, json, random, time, urllib.request, urllib.parse
from datetime import datetime

BLOG_ID = os.environ.get("BLOG_ID", "").strip()
CLIENT_ID = os.environ.get("CLIENT_ID", "").strip()
CLIENT_SECRET = os.environ.get("CLIENT_SECRET", "").strip()
REFRESH_TOKEN = os.environ.get("REFRESH_TOKEN", "").strip()
PIXABAY_KEY = os.environ.get("PIXABAY_KEY", "").strip()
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
    d = "oauth2" + chr(46) + "googleapis" + chr(46) + "com"
    url = "https://" + d + "/token"
    data = urllib.parse.urlencode({
        "client_id": CLIENT_ID, "client_secret": CLIENT_SECRET,
        "refresh_token": REFRESH_TOKEN, "grant_type": "refresh_token"
    }).encode()
    req = urllib.request.Request(url, data=data, method="POST")
    with urllib.request.urlopen(req, timeout=25) as r:
        return json.loads(r.read().decode())["access_token"]

def get_titles(token):
    try:
        b_host = "www" + chr(46) + "googleapis" + chr(46) + "com"
        req = urllib.request.Request(f"https://{b_host}/blogger/v3/blogs/{BLOG_ID}/posts?maxResults=50&fields=items(title)", headers={"Authorization": f"Bearer {token}"})
        with urllib.request.urlopen(req, timeout=20) as r:
            return [x["title"] for x in json.loads(r.read().decode()).get("items", []) if "title" in x]
    except Exception:
        return []

def get_pixabay_image(query):
    if not PIXABAY_KEY:
        return ""
    try:
        q = urllib.parse.quote(query)
        p_host = "pixabay" + chr(46) + "com"
        p_url = f"https://{p_host}/api/?key={PIXABAY_KEY}&q={q}&image_type=photo&orientation=horizontal&safesearch=true&per_page=5"
        req = urllib.request.Request(p_url, headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(req, timeout=20) as r:
            hits = json.loads(r.read().decode()).get("hits", [])
            if hits:
                return random.choice(hits)["webformatURL"]
    except Exception as e:
        print(f"Pixabay warning: {e}", flush=True)
    return ""

def ask_ai(prompt):
    g_host = "generativelanguage" + chr(46) + "googleapis" + chr(46) + "com"
    for key in KEYS:
        models = []
        try:
            with urllib.request.urlopen(f"https://{g_host}/v1beta/models?key={key}", timeout=15) as mr:
                m_list = json.loads(mr.read().decode()).get("models", [])
                for m in m_list:
                    m_name = m.get("name", "").split("/")[-1]
                    methods = m.get("supportedGenerationMethods", [])
                    if "generateContent" in methods and "flash" in m_name and "image" not in m_name and "audio" not in m_name:
                        models.append(m_name)
        except Exception as e:
            print(f"Model list warning: {e}", flush=True)
        if not models:
            models = ["gemini-3-flash-preview", "gemini-2.5-flash"]
        for model in models:
            try:
                url = f"https://{g_host}/v1beta/models/{model}:generateContent?key={key}"
                body = json.dumps({
                    "contents": [{"parts": [{"text": prompt}]}]
                }).encode("utf-8")
                req = urllib.request.Request(url, data=body, headers={"Content-Type": "application/json"}, method="POST")
                with urllib.request.urlopen(req, timeout=45) as r:
                    res = json.loads(r.read().decode("utf-8"))
                    cand = next(iter(res["candidates"]))
                    part = next(iter(cand["content"]["parts"]))
                    return part["text"]
            except Exception as e:
                print(f"Failover ({model}): {e}", flush=True)
                time.sleep(2)
    raise RuntimeError("All keys failed")

def publish(token, title, html, labels):
    b_host = "www" + chr(46) + "googleapis" + chr(46) + "com"
    body = json.dumps({"kind": "blogger#post", "blog": {"id": BLOG_ID}, "title": title, "content": html, "labels": labels}).encode()
    req = urllib.request.Request(f"https://{b_host}/blogger/v3/blogs/{BLOG_ID}/posts/", data=body, headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json"}, method="POST")
    with urllib.request.urlopen(req, timeout=30) as r:
        print("Published:", json.loads(r.read().decode()).get("title"), labels, flush=True)

def make_post(token, old_titles, is_breaking):
    yr = datetime.now().year
    avoid = "; ".join(old_titles[-20:]) if old_titles else "None"
    if is_breaking:
        us_eu = [(name, cont) for name, cont in COUNTRIES if cont in ("North America", "Europe")]
        country, cont = random.choice(us_eu)
        labels = [country, "News", "Breaking News", cont]
        img_url = get_pixabay_image(f"{country} city business") or get_pixabay_image("world news finance")
        prompt = f"Write a 100% original, copyright-free US-English trending news analysis (700 words) on {country} ({cont}) in {yr}. Avoid these titles: [{avoid}]. Return ONLY valid JSON with keys 'title' and 'html_body' using <h2>, <p>, <ul>, <li>, <strong>."
    else:
        country, cont = random.choice(COUNTRIES)
        cat = random.choice(list(ANGLES.keys()))
        angle = random.choice(ANGLES[cat])
        labels = [country, cat, cont]
        img_url = get_pixabay_image(f"{country} {cat}") or get_pixabay_image(cat)
        prompt = f"Write a 100% original, copyright-free US-English guide (750 words) for {country} ({cont}) on '{cat}: {angle}' in {yr}. Avoid these titles: [{avoid}]. Return ONLY valid JSON with keys 'title' and 'html_body' using <h2>, <p>, <ul>, <li>, <strong>. Add an official portal disclaimer at the end."

    raw = ask_ai(prompt).strip()
    data = json.loads(raw[raw.find("{"):raw.rfind("}") + 1])
    title, html_body = data["title"], data["html_body"]
    if any(title.lower() == t.lower() for t in old_titles):
        return
    old_titles.append(title)
    
    img_tag = f'<div style="margin-bottom:20px;text-align:center;"><img src="{img_url}" alt="{title}" style="width:100%;max-height:430px;object-fit:cover;border-radius:10px;"/></div>\n' if img_url else ""
    publish(token, title, img_tag + html_body, labels)

if __name__ == "__main__":
    batch_count = random.randint(1, 4)
    print(f"Starting WORA Auto Poster | Batch target: {batch_count} posts", flush=True)
    tk = get_token()
    ts = get_titles(tk)
    for i in range(batch_count):
        try:
            is_brk = (i == 0) if batch_count > 1 else (random.random() < 0.4)
            make_post(tk, ts, is_brk)
            time.sleep(random.randint(6, 15))
        except Exception as e:
            print(f"Error post {i+1}: {e}", flush=True)
