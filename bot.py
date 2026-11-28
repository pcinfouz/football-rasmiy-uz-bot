import os
import random
import requests
from datetime import datetime
from google import genai

BOT_TOKEN = os.getenv("BOT_TOKEN", "")
CHANNEL_ID = os.getenv("CHANNEL_ID", "@FootBallRasmiy_Uz")
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "")

client = genai.Client(api_key=GEMINI_API_KEY)

POST_MODES = [
    "gol_tezkor",
    "transfer_mish",
    "fakt_statistika",
    "hazil_mem"
]

def generate_football_post() -> str:
    mode = random.choice(POST_MODES)

    if mode == "gol_tezkor":
        style_guide = """
Usul: Rasmdagi tezkor gol/natija uslubi.
Masalan:
"GOL! GOL! GOL!
'Nottingem' 3:1 'Chelsi'
Gol: Gibbs-Uayt 73' dubl
@FootBallRasmiy_Uz"
Eslatma: Aniq bo'lmagan "bugungi jonli gol"ni o'ylab topma; klassik yoki tarixiy/mashhur o'yin lahzasi yoki futbol mavzusidagi qisqa tezkor xabar tarzida yoz, yolg'on yangilik chiqarma.
"""
    elif mode == "transfer_mish":
        style_guide = """
Usul: Transfer va klublar atrofidagi qiziqarli gap-so'z / tahlil.
Qisqa, o'tkir, 2-3 jumla, o'zbek lotin alifbosida. Oxirida @FootBallRasmiy_Uz.
"""
    elif mode == "fakt_statistika":
        style_guide = """
Usul: APL, Chempionlar ligasi yoki top futbolchilar (Salah, Haaland, Mbappe, Bellingham, Ronaldo, Messi, Van Dijk va b.) haqida qisqa va aniq fakt/statistika.
2-3 jumla, o'zbek lotin alifbosida. Oxirida @FootBallRasmiy_Uz.
"""
    else:
        style_guide = """
Usul: Futbol muxlislari uchun yengil hazil yoki kinoyali qisqa post.
2-3 jumla, o'zbek lotin alifbosida. Oxirida @FootBallRasmiy_Uz.
"""

    prompt = f"""
Sen "FootBallRasmiyUz" Telegram kanali uchun yozuvchi AI muharrirsan.
{style_guide}

Qoidalar:
- Faqat ishonchli va o'ylab chiqarilmagan futbol ma'lumotlaridan foydalan.
- Ortiqcha kirish so'zlari yozma, faqat kanalga tashlanadigan tayyor matnni chiqar.
- Har post oxirida "@FootBallRasmiy_Uz" bo'lsin.
"""
    response = client.models.generate_content(
        model="gemini-2.5-flash",
        contents=prompt,
    )
    return response.text.strip()

def send_to_telegram(text: str):
    url = f"https://api.telegram.org/bot{BOT_TOKEN}/sendMessage"
    payload = {
        "chat_id": CHANNEL_ID,
        "text": text,
        "parse_mode": "HTML"
    }
    r = requests.post(url, json=payload, timeout=20)
    r.raise_for_status()
    print(f"[{datetime.now()}] Post muvaffaqiyatli yuborildi!")

if __name__ == "__main__":
    post_text = generate_football_post()
    send_to_telegram(post_text)
