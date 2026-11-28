import os
import random
import requests
from datetime import datetime
from google import genai
from google.genai import types

BOT_TOKEN = os.getenv("BOT_TOKEN", "")
CHANNEL_ID = os.getenv("CHANNEL_ID", "@FootBallRasmiy_Uz")
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "")
IMAGES_DIR = "images"

client = genai.Client(api_key=GEMINI_API_KEY)


def get_random_image() -> str:
    if not os.path.isdir(IMAGES_DIR):
        raise FileNotFoundError(f"'{IMAGES_DIR}' papkasi topilmadi. Repozitoriyaga 'images/' papka ochib rasm qo'ying.")

    files = [
        os.path.join(IMAGES_DIR, f)
        for f in os.listdir(IMAGES_DIR)
        if f.lower().endswith((".jpg", ".jpeg", ".png", ".webp"))
    ]
    if not files:
        raise FileNotFoundError(f"'{IMAGES_DIR}' papkasida rasm (.jpg, .png, .webp) topilmadi.")

    return random.choice(files)


def guess_mime_type(path: str) -> str:
    ext = os.path.splitext(path)[1].lower()
    if ext == ".png":
        return "image/png"
    if ext == ".webp":
        return "image/webp"
    return "image/jpeg"


def generate_caption_for_image(image_path: str) -> str:
    with open(image_path, "rb") as f:
        img_bytes = f.read()

    prompt = """
Sen "FootBallRasmiyUz" Telegram kanali uchun muharrirsan.
Rasmdagi futbol mavzusi, o'yinchi yoki holatga mos qisqa, jonli va aniq post yoz.

Qoidalar:
- Faqat o'zbek lotin alifbosida yoz.
- Rasmda aniq ko'rinmagan yoki tasdiqlanmagan "kecha/bugun falon hisob bo'ldi" deb uydirma yozma.
- 2-4 qator bo'lsin, ortiqcha kirish so'zlari yozma.
- Oxirgi qatorda albatta @FootBallRasmiy_Uz bo'lsin.
"""
    response = client.models.generate_content(
        model="gemini-3.8-flash",
        contents=[
            types.Part.from_bytes(data=img_bytes, mime_type=guess_mime_type(image_path)),
            prompt,
        ],
    )
    return response.text.strip()[:1024]


def send_photo_to_telegram(image_path: str, caption: str):
    url = f"https://api.telegram.org/bot{BOT_TOKEN}/sendPhoto"
    with open(image_path, "rb") as img_file:
        files = {"photo": img_file}
        data = {
            "chat_id": CHANNEL_ID,
            "caption": caption,
            "parse_mode": "HTML",
        }
        r = requests.post(url, data=data, files=files, timeout=30)
        r.raise_for_status()
    print(f"[{datetime.now()}] Rasm va post yuborildi: {image_path}")


if __name__ == "__main__":
    chosen_image = get_random_image()
    post_caption = generate_caption_for_image(chosen_image)
    send_photo_to_telegram(chosen_image, post_caption)
