"""Download one Wikipedia photo per shopping item into img/ and write img/index.json.
Run by .github/workflows/photos.yml. Only looks up items that don't have a photo yet."""
import json, os, re, time, urllib.parse, urllib.request

UA = "FamilyShoppingList/1.0 (https://github.com/jboyster22-hub/shopping)"
API = "https://en.wikipedia.org/w/api.php?format=json&formatversion=2&prop=pageimages&piprop=thumbnail&pithumbsize=240&redirects=1&action=query"
FS = ("https://firestore.googleapis.com/v1/projects/family-shopping-app-4f8ae/databases/(default)/documents/"
      "lists/fam-5128db02c865/items?pageSize=300&key=AIzaSyDDkz3PtqsP_8LqdlyFliwHTNGgqocThJ8")

def get(url, raw=False):
    for i in range(5):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": UA}), timeout=30) as r:
                b = r.read()
                return b if raw else json.loads(b)
        except urllib.error.HTTPError as e:
            if e.code in (429, 503) and i < 4:
                time.sleep(5 * (i + 1)); continue
            raise

def slug(n): return re.sub(r"[^a-z0-9]+", "-", n.lower()).strip("-")

titles = json.load(open("tools/titles.json"))
names = set(titles)
try:
    for d in get(FS).get("documents", []):
        n = d.get("fields", {}).get("n", {}).get("stringValue")
        if n: names.add(n)
except Exception as e:
    print("Firestore read failed:", e)

os.makedirs("img", exist_ok=True)
idx = json.load(open("img/index.json")) if os.path.exists("img/index.json") else {}
for n in names:
    if titles.get(n) == "": idx[n] = ""  # "" in titles.json = keep the cartoon
todo = sorted(n for n in names if titles.get(n) != "" and not (idx.get(n) and os.path.exists(idx[n])))
print(len(names), "items,", len(todo), "to look up")

def thumb(n):
    t = titles.get(n, n)
    q = get(API + "&titles=" + urllib.parse.quote(t)).get("query", {})
    for pg in q.get("pages", []):
        if pg.get("thumbnail"): return pg["thumbnail"]["source"]
    q = get(API + "&generator=search&gsrlimit=1&gsrsearch=" + urllib.parse.quote(n + " food")).get("query", {})
    for pg in q.get("pages", []):
        if pg.get("thumbnail"): return pg["thumbnail"]["source"]
    return None

found = 0
for n in todo:
    try:
        u = thumb(n); time.sleep(1)
        if not u: idx[n] = ""; continue
        ext = ".png" if u.lower().endswith(".png") else ".jpg"
        f = "img/" + slug(n) + ext
        open(f, "wb").write(get(u, raw=True)); time.sleep(1)
        idx[n] = f; found += 1
    except Exception as e:
        print("skip", n, e)
json.dump(dict(sorted(idx.items())), open("img/index.json", "w"), indent=0, ensure_ascii=False)
print("new photos:", found, "total:", sum(1 for v in idx.values() if v))
