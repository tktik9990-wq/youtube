import json, os, time, requests

BUFFER_API_KEY = os.environ["BUFFER_API_KEY"].strip()
BASE_URL = os.environ["BASE_URL"].strip()

if "\n" in BUFFER_API_KEY or "\r" in BUFFER_API_KEY:
    raise SystemExit("BUFFER_API_KEY contiene un salto de línea tras strip()")
if "\n" in BASE_URL or "\r" in BASE_URL:
    raise SystemExit("BASE_URL contiene un salto de línea tras strip()")


def api(query, variables=None):
    r = requests.post(
        "https://api.buffer.com",
        timeout=60,
        json={"query": query, "variables": variables or {}},
        headers={"Authorization": f"Bearer {BUFFER_API_KEY}"},
    )
    d = r.json()
    if d.get("errors"):
        raise SystemExit(d["errors"])
    return d["data"]


meta = json.load(open("meta.json", encoding="utf-8"))
url = BASE_URL.rstrip("/") + "/" + meta["archivo"]

for _ in range(30):
    if requests.head(url, timeout=30).status_code == 200:
        break
    time.sleep(10)
else:
    raise SystemExit("El vídeo no está accesible: " + url)

org = api("query{account{organizations{id}}}")["account"]["organizations"][0]["id"]
canales = api(
    "query($i:ChannelsInput!){channels(input:$i){id service}}",
    {"i": {"organizationId": org}},
)["channels"]
canal = next(c["id"] for c in canales if c["service"] == "youtube")

res = api(
    """mutation($i:CreatePostInput!){createPost(input:$i){
  __typename ... on PostActionSuccess{post{id}} ... on MutationError{message}}}""",
    {"i": {
        "channelId": canal,
        "text": meta["descripcion"],
        "schedulingType": "automatic",
        "mode": "shareNow",
        "assets": [{"video": {"url": url}}],
        "metadata": {
            "youtube": {
                "title": meta.get("titulo", "Expediente Absurdo"),
                "privacy": "public",
                "categoryId": "23",
                "isAiGenerated": True,
                "madeForKids": False,
                "notifySubscribers": True,
            }
        },
    }},
)["createPost"]

print(res)
if res["__typename"] != "PostActionSuccess":
    raise SystemExit(1)
