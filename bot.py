import os
import random
import tempfile
import requests
from datetime import datetime
from google import genai

BOT_TOKEN = os.getenv("BOT_TOKEN", "")
CHANNEL_ID = os.getenv("CHANNEL_ID", "@FootBallRasmiy_Uz")
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "")

client = genai.Client(api_key=GEMINI_API_KEY)

SEARCH_QUERIES = [
    "football stadium match",
    "soccer player celebration",
    "football goal kick",
    "soccer ball pitch",
    "football manager coach",
]

TOPICS = [
    "Chempionlar ligasi yoki APL tarixidagi qiziqarli va aniq fakt yoki statistika",
    "Top futbolchilar (Salah, Haaland, Mbappe, Bellingham, Messi, Ronaldo, Van Dijk) haqida qisqa aniq fakt",
    "Futbol muxlislari uchun yengil, kulgili va aniq hazil yoki kinoyali qisqa post",
    "Klublar va murabbiylar taktikasi yoki futbol qoidalari haqida qisqa tahlil",
]


def generate_football_post() -> str:
    topic = random.choice(TOPICS)

    prompt = f"""
Sen "FootBallRasmiyUz" Telegram kanali uchun muharrirsan.
Mavzu: {topic}.

Qat'iy qoidalar:
- Faqat o'zbek lotin alifbosida yoz.
- Hech qanday o'yin hisobi, gol muallifi yoki "bugun/kecha o'tgan o'yin" haqida o'ylab yozma.
- Faqat ishonchli umumiy futbol faktlari, statistika, tahlil yoki yengil hazil yoz.
- Qisqa va o'qishli bo'lsin (3-5 qator).
- Oxirgi qatorda albatta @FootBallRasmiy_Uz bo'lsin.
- Kirish yoki izoh qo'shma, faqat tayyor post matnini ber.
"""
    response = client.models.generate_content(
        model="gemini-3.8-flash",
        contents=prompt,
    )
    return response.text.strip()[:1024]


def fetch_football_image_file() -> str | None:
    query = random.choice(SEARCH_QUERIES)
    url = "https://commons.wikimedia.org/w/api.php"
    params = {
        "action": "query",
        "format": "json",
        "generator": "search",
        "gsrnamespace": "6",  # File namespace
        "gsrsearch": f"{query} filetype:bitmap",
        "gsrlimit": "10",
        "prop": "imageinfo",
        "iiprop": "url|mime",
    }
    headers = {"User-Agent": "FootBallRasmiyUzBot/1.0"}

    try:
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
            if mime in ("image/jpeg", "image/png") and img_url.startswith("http"):
                candidates.append(img_url)

        random.shuffle(candidates)
        for img_url in candidates:
            img_resp = requests.get(img_url, headers=headers, timeout=25)
            if img_resp.status_code == 200 and len(img_resp.content) > 10_000:
                ext = ".png" if "png" in img_url.lower() else ".jpg"
                tmp = tempfile.NamedTemporaryFile(delete=False, suffix=ext)
                tmp.write(img_resp.content)
                tmp.close()
                return tmp.name
    except Exception as e:
        print(f"Rasm olishda ogohlantirish: {e}")

    return None


def send_post_to_telegram(text: str, image_path: str | None):
    if image_path and os.path.exists(image_path):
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
            return
        finally:
            try:
                os.remove(image_path)
            except OSError:
                pass

    url = f"https://api.telegram.org/bot{BOT_TOKEN}/sendMessage"
    r = requests.post(
        url,
        json={"chat_id": CHANNEL_ID, "text": text, "parse_mode": "HTML"},
        timeout=20,
    )
    r.raise_for_status()
    print(f"[{datetime.now()}] Matnli post yuborildi (rasm topilmadi)!")


if __name__ == "__main__":
    post_text = generate_football_post()
    img_path = fetch_football_image_file()
    send_post_to_telegram(post_text, img_path)
