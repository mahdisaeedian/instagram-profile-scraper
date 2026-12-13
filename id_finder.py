from googlesearch import search
import re
import openpyxl
import time

# ---------- Keywords ----------
keywords = [
    "لباس مجلسی"
]

results_per_keyword = 10  # Number of results to fetch per keyword

# ---------- Excel Setup ----------
wb = openpyxl.Workbook()
ws = wb.active
ws.title = "Instagram Usernames"
ws.append(["Keyword", "Instagram Username", "Profile URL"])

# ---------- Extract Usernames ----------
def extract_usernames_from_google(query, max_results=10):
    usernames = set()
    for url in search(query, num_results=max_results):
        match = re.search(r"instagram\.com/([a-zA-Z0-9_.]+)/?", url)
        if match:
            username = match.group(1)
            if username.lower() not in ['explore', 'p', 'reel', 'tv', 'stories']:
                usernames.add((username, url))
        time.sleep(1)
    return list(usernames)

# ---------- Main Process ----------
for keyword in keywords:
    print(f"\n🔍 Searching for: {keyword}")
    query = f"site:instagram.com {keyword}"
    usernames = extract_usernames_from_google(query, max_results=results_per_keyword)

    for username, url in usernames:
        print(f"✅ Found: {username} → {url}")
        ws.append([keyword, username, url])
        time.sleep(1)

# ---------- Save Excel ----------
output_file = "output/instagram_usernames_from_google.xlsx"
wb.save(output_file)
print(f"\n📁 Done! Saved results to: {output_file}")
