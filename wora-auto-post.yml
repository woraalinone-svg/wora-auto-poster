name: WORA Randomized US-Time Auto Posts

on:
  schedule:
    # প্রতি ২০ মিনিটে একবার চেক করে (UTC 12:00-04:59 = আমেরিকার সকাল থেকে রাত)।
    # আসলে পোস্ট হবে কিনা তা নিচের "Random gate" ধাপ ঠিক করে।
    - cron: '*/20 12-23,0-4 * * *'
  workflow_dispatch:
    inputs:
      force:
        description: 'এখনই পোস্ট করুন (random gate বাদ দিয়ে)'
        type: boolean
        default: false

# একসাথে দুটি রান যেন না চলে
concurrency:
  group: wora-posting
  cancel-in-progress: false

permissions:
  contents: write

jobs:
  publish-posts:
    runs-on: ubuntu-latest
    timeout-minutes: 30
    steps:
      - name: Checkout Repository
        uses: actions/checkout@v4

      - name: Set up Python
        uses: actions/setup-python@v5
        with:
          python-version: '3.11'

      - name: Random gate (এই রানে পোস্ট হবে কিনা)
        id: gate
        env:
          FORCE: ${{ github.event.inputs.force }}
          JITTER_MAX: '540'
        run: |
          python3 - <<'PY'
          import os, random, datetime, zoneinfo

          et = zoneinfo.ZoneInfo("America/New_York")
          now = datetime.datetime.now(et)
          force = os.environ.get("FORCE") == "true"

          # আমেরিকান সময়ে ঘণ্টা অনুযায়ী পোস্টের সম্ভাবনার ওজন
          W = {7: .5, 8: .8, 9: 1.0, 10: 1.1, 11: 1.2, 12: 1.2, 13: 1.1,
               14: 1.1, 15: 1.1, 16: 1.0, 17: 1.0, 18: 1.1, 19: 1.2,
               20: 1.2, 21: 1.0, 22: .7, 23: .5, 0: .3, 1: .15}

          # প্রতিদিনের লক্ষ্য আলাদা (তারিখ দিয়ে ঠিক হয়, দিনভর একই থাকে)
          day = random.Random(now.strftime("%Y-%m-%d") + "-wora-salt-change-me")
          r = day.random()
          if r < 0.10:
              target = day.randint(6, 11)      # ধীর দিন
          elif r < 0.90:
              target = day.randint(14, 24)     # সাধারণ দিন
          else:
              target = day.randint(25, 30)     # ব্যস্ত দিন

          runs_per_hour = 3                    # */20 => ঘণ্টায় ৩ বার
          total_weight = runs_per_hour * sum(W.values())
          w = W.get(now.hour, 0)
          p = min(0.9, target * w / total_weight)

          rng = random.SystemRandom()
          go = force or (rng.random() < p)
          jitter = 0 if force else rng.randint(0, int(os.environ["JITTER_MAX"]))

          print(f"ET time={now:%Y-%m-%d %H:%M} target={target} p={p:.2f} go={go} jitter={jitter}s")
          with open(os.environ["GITHUB_OUTPUT"], "a") as f:
              f.write(f"go={'true' if go else 'false'}\n")
              f.write(f"jitter={jitter}\n")
          PY

      - name: Random delay (মিনিট এলোমেলো করতে)
        if: steps.gate.outputs.go == 'true'
        run: sleep ${{ steps.gate.outputs.jitter }}

      - name: Run WORA Auto Poster
        if: steps.gate.outputs.go == 'true'
        env:
          BLOG_ID: ${{ secrets.BLOG_ID }}
          CLIENT_ID: ${{ secrets.CLIENT_ID }}
          CLIENT_SECRET: ${{ secrets.CLIENT_SECRET }}
          REFRESH_TOKEN: ${{ secrets.REFRESH_TOKEN }}
          GEMINI_KEY_1: ${{ secrets.GEMINI_KEY_1 }}
          GEMINI_KEY_2: ${{ secrets.GEMINI_KEY_2 }}
          PIXABAY_KEY: ${{ secrets.PIXABAY_KEY }}
          POSTS_PER_RUN: '1'
        run: python auto_post.py
