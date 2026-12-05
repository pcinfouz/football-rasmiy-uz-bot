import os
import random
import tempfile
import time
import requests
from datetime import datetime, timedelta, timezone
from google import genai
from google.genai import errors

BOT_TOKEN = os.getenv("BOT_TOKEN", "")
CHANNEL_ID = os.getenv("CHANNEL_ID", "@FootBallRasmiy_Uz")
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "")
FOOTBALL_API_KEY = os.getenv("FOOTBALL_API_KEY", "")  # football-data.org API key

client = genai.Client(api_key=GEMINI_API_KEY)

MODELS = [
    "gemini-2.5-flash",
    "gemini-2.0-flash",
]

# Kuzatiladigan ligalar (football-data.org kodlari)
COMPETITIONS = [
    "PL",   # Premier League
    "PD",   # La Liga
    "BL1",  # Bundesliga
    "SA",   # Serie A
    "FL1",  # Ligue 1
    "CL",   # Champions League
    "EL",   # Europa League
]

SEARCH_QUERIES = [
    "football match stadium crowd",
    "soccer players celebrating goal",
    "football pitch action",
    "premier league match",
]


def get_yesterdays_matches() -> list[dict]:
    """Kechagi o'yinlarni football-data.org dan oladi."""
    if not FOOTBALL_API_KEY:
        print("FOOTBALL_API_KEY yo'q, umumiy post yoziladi.")
        return []

    yesterday = (datetime.now(timezone.utc) - timedelta(days=1)).strftime("%Y-%m-%d")
    headers = {"X-Auth-Token": FOOTBALL_API_KEY}
    matches = []

    for comp in COMPETITIONS:
        try:
            url = f"https://api.football-data.org/v4/competitions/{comp}/matches"
            params = {"dateFrom": yesterday, "dateTo": yesterday, "status": "FINISHED"}
            resp = requests.get(url, headers=headers, params=params, timeout=15)
            if resp.status_code == 200:
                data = resp.json()
                for m in data.get("matches", []):
                    if m.get("status") == "FINISHED":
                        matches.append({
                            "competition": data.get("competition", {}).get("name", comp),
                            "home": m["homeTeam"]["name"],
                            "away": m["awayTeam"]["name"],
                            "home_score": m["score"]["fullTime"]["home"],
                            "away_score": m["score"]["fullTime"]["away"],
                            "scorers": extract_scorers(m),
                            "date": yesterday,
                        })
            time.sleep(0.5)
        except Exception as e:
            print(f"[{comp}] xato: {e}")

    return matches


def extract_scorers(match: dict) -> str:
    """Gol muallifi va daqiqalarini matnda qaytaradi."""
    goals = match.get("goals", [])
    if not goals:
        return ""
    lines = []
    for g in goals:
        scorer = g.get("scorer", {}).get("name", "")
        minute = g.get("minute", "")
        team = g.get("team", {}).get("name", "")
        own = g.get("type", "") == "OWN_GOAL"
        if scorer:
            tag = " (o'z darvozasiga)" if own else ""
            lines.append(f"{scorer}{tag} {minute}'")
    return ", ".join(lines)


def generate_match_post(match: dict) -> str:
    """O'yin natijasi bo'yicha post yozadi."""
    scorers_line = f"\nGollar: {match['scorers']}" if match['scorers'] else ""
    prompt = f"""
Sen "FootBallRasmiyUz" Telegram kanalining muharririsan.
Quyidagi kechagi o'yin natijasi asosida qisqa, jonli post yoz:

Liga: {match['competition']}
Jamoalar: {match['home']} {match['home_score']} – {match['away_score']} {match['away']}
Sana: {match['date']}{scorers_line}

Qat'iy qoidalar:
- Faqat o'zbek lotin alifbosida yoz.
- O'yin natijasini, gollarni va gol muallifi(lar)ni aniq yoz.
- Jonli, qiziqarli til ishlat — muxlislar o'qiyotganday his qilsin.
- 4-6 qator.
- Oxirgi qatorda albatta @FootBallRasmiy_Uz bo'lsin.
- Kirish yoki izoh qo'shma, faqat tayyor post matnini ber.
- Emoji ishlat (futbol, olov, bayroq va h.k.)
"""
    return _call_gemini(prompt)


def generate_general_post() -> str:
    """O'yin natijasi bo'lmasa umumiy futbol posti."""
    topics = [
        "Bugungi eng so'nggi futbol yangiligi yoki eng katta ligalarda bo'layotgan muhim voqea",
        "Top futbolchilar (Salah, Haaland, Mbappe, Bellingham) haqida umumiy tan olingan fakt",
        "Futbol tarixidagi eng qiziqarli rekord yoki unutilmas moment",
        "Futbol muxlislari uchun yengil va kulgili hazil",
    ]
    topic = random.choice(topics)
    prompt = f"""
Sen "FootBallRasmiyUz" Telegram kanalining muharririsan.
Mavzu: {topic}

Qat'iy qoidalar:
- Faqat o'zbek lotin alifbosida yoz.
- "Bugun", "kecha", "hozir" kabi vaqtga bog'liq taxminlar ishlatma (agar mavzu shu bo'lmasa).
- Qisqa bo'lsin (3-5 qator).
- Oxirgi qatorda albatta @FootBallRasmiy_Uz bo'lsin.
- Kirish yoki izoh qo'shma, faqat tayyor post matnini ber.
- Emoji ishlat ⚽🔥
"""
    return _call_gemini(prompt)


def _call_gemini(prompt: str) -> str:
    last_err = None
    for model_name in MODELS:
        for attempt in range(3):
            try:
                response = client.models.generate_content(
                    model=model_name,
                    contents=prompt,
                )
                if response and response.text:
                    return response.text.strip()[:1024]
            except errors.APIError as e:
                last_err = e
                print(f"[{model_name}] urinish {attempt + 1} xatosi: {e}")
                time.sleep(2 * (attempt + 1))
    raise RuntimeError(f"Barcha modellarda xato: {last_err}")


def try_wikimedia_image() -> str | None:
    query = random.choice(SEARCH_QUERIES)
    url = "https://commons.wikimedia.org/w/api.php"
    params = {
        "action": "query",
        "format": "json",
        "generator": "search",
        "gsrnamespace": "6",
        "gsrsearch": f"{query} filetype:bitmap",
        "gsrlimit": "20",
        "prop": "imageinfo",
        "iiprop": "url|mime|size",
    }
    headers = {"User-Agent": "FootBallRasmiyUzBot/1.0"}

    resp = requests.get(url, params=params, headers=headers, timeout=20)
    resp.raise_for_status()
    pages = resp.json().get("query", {}).get("pages", {})

    candidates = []
    for page in pages.values():
        infos = page.get("imageinfo", [])
        if not infos:
            continue
        info = infos[0]
        img_url = info.get("url", "")
        mime = info.get("mime", "")
        size = info.get("size", 0)
        if mime in ("image/jpeg", "image/png") and 50_000 < size < 5_000_000 and img_url.startswith("http"):
            candidates.append(img_url)

    random.shuffle(candidates)
    for img_url in candidates[:5]:
        try:
            img_resp = requests.get(img_url, headers=headers, timeout=25)
            if img_resp.status_code == 200 and len(img_resp.content) > 50_000:
                ext = ".png" if "png" in img_url.lower() else ".jpg"
                tmp = tempfile.NamedTemporaryFile(delete=False, suffix=ext)
                tmp.write(img_resp.content)
                tmp.close()
                return tmp.name
        except Exception:
            continue
    return None


def fetch_football_image_file() -> str | None:
    try:
        return try_wikimedia_image()
    except Exception as e:
        print(f"Rasm olishda xato: {e}")
        return None


def send_photo_only(text: str, image_path: str | None):
    if not image_path or not os.path.exists(image_path):
        print(f"[{datetime.now()}] Rasm topilmadi — post yuborilmadi.")
        return

    url = f"https://api.telegram.org/bot{BOT_TOKEN}/sendPhoto"
    try:
        with open(image_path, "rb") as f:
            r = requests.post(
                url,
                data={"chat_id": CHANNEL_ID, "caption": text, "parse_mode": "HTML"},
                files={"photo": f},
                timeout=30,
            )
            r.raise_for_status()
        print(f"[{datetime.now()}] Rasm bilan post yuborildi!")
    finally:
        try:
            os.remove(image_path)
        except OSError:
            pass


if __name__ == "__main__":
    matches = get_yesterdays_matches()

    if matches:
        # Eng qiziqarli o'yinni tanlash (ko'p gol bo'lgan)
        matches.sort(
            key=lambda m: (m["home_score"] or 0) + (m["away_score"] or 0),
            reverse=True,
        )
        chosen = matches[0]
        print(f"O'yin tanlandi: {chosen['home']} vs {chosen['away']} ({chosen['competition']})")
        post_text = generate_match_post(chosen)
    else:
        print("Kechagi o'yinlar topilmadi — umumiy post yoziladi.")
        post_text = generate_general_post()

    img_path = fetch_football_image_file()
    send_photo_only(post_text, img_path)
