from fastapi import FastAPI, Request
import httpx
import time
import os

app = FastAPI()

# ==== TES IDENTIFIANTS (avec ton nouveau token Meta) ====

# =======================================================

last_used = {}
DISCLAIMER = "\n\nLafiyaBot ba likita ba ne. Wannan bayani ne kawai daga WHO. JE ASIBITI NAN TAKE idan kana jin ciwo mai tsanani."

async def ask_grok(text: str) -> str:
    async with httpx.AsyncClient(timeout=40) as client:
        try:
            r = await client.post(
                "https://api.x.ai/v1/chat/completions",
                headers={
                    "Authorization": f"Bearer {GROK_KEY}",
                    "Content-Type": "application/json"  # ← Ajout pour éviter 404
                },
                json={
                    "model": "grok-3",  # ← Modèle gratuit actuel (grok-beta obsolète depuis 2025)
                    "messages": [
                        {"role": "system", "content": "Ka amsa a harshen Hausa na Kano da kyau, a takaice, da ladabi. Ka ƙara da cewa su je asibiti idan sun ji ciwo mai tsanani."},
                        {"role": "user", "content": text}
                    ],
                    "temperature": 0.7,
                    "max_tokens": 300
                }
            )
            r.raise_for_status()
            return r.json()["choices"][0]["message"]["content"]
        except Exception as e:
            print(f"Erreur Grok détaillée : {e}")  # ← Log pour debug (regarde ton terminal)
            return "Na ji tambayarka, amma na sami matsala a sadarwa da Grok. Za mu gyara nan take. A lokacin nan, idan kana jin ciwo, je asibiti kai tsaye."

@app.get("/webhook")
async def verify(r: Request):
    if r.query_params.get("hub.verify_token") == "lafiyabot123":
        return int(r.query_params.get("hub.challenge"))
    return "Wrong token", 403

@app.post("/webhook")
async def receive(r: Request):
    data = await r.json()
    print("Webhook reçu →", data)
    try:
        for msg in data.get("entry", [{}])[0].get("changes", [{}])[0].get("value", {}).get("messages", []):
            sender = msg["from"]
            text = msg["text"]["body"]
            now = time.time()
            if sender in last_used and now - last_used[sender] < 30:
                continue
            last_used[sender] = now
            reply = await ask_grok(text)
            reply += DISCLAIMER
            httpx.post(
                f"https://graph.facebook.com/v20.0/{PHONE_NUMBER_ID}/messages",
                headers={"Authorization": f"Bearer {TOKEN}"},
                json={
                    "messaging_product": "whatsapp",
                    "to": sender,
                    "type": "text",
                    "text": {"body": reply}
                }
            )
    except Exception as e:
        print("Erreur webhook :", e)
    return {"status": "ok"}
