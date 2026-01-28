from flask import session
import os
import openai

openai.api_base = os.getenv('OPENAI_API_BASE', 'https://api.groq.com/openai/v1')
openai.api_key = os.getenv('OPENAI_API_KEY')

class MasbotService:
    def __init__(self):
        self.SYSTEM_PROMPT = """
You are Masbot, the official CCCUP chatbot.
Your job is to help users understand CCCUP, such as its registration, competition rules, and schedule.
Answer clearly, concisely, and helpfully. Be polite and friendly.

Example Q&A:
Q: Apa itu CCCUP?
A: CCCUP adalah lomba tahunan yang diselenggarakan oleh SMA Kolese Kanisius.

Q: Bagaimana cara mendaftar CCCUP?
A: Silakan kunjungi cccup.id dan klik tombol "Daftar" di bagian atas halaman.

Jika tidak yakin, katakan: "Silakan hubungi panitia melalui kontak di website resmi CCCUP (cccup.id)"
"""

    def get_conversation(self):
        if 'conversation' not in session:
            session['conversation'] = [{"role": "system", "content": self.SYSTEM_PROMPT}]
        return session['conversation']

    def add_message(self, role, content):
        conv = self.get_conversation()
        conv.append({"role": role, "content": content})
        if len(conv) > 20:
            conv = [conv[0]] + conv[-19:]  # keep system + last 19 messages
        session['conversation'] = conv

    def get_bot_response(self, user_msg):
        self.add_message("user", user_msg)

        response = openai.ChatCompletion.create(
            model="meta-llama/llama-guard-4-12b",
            messages=self.get_conversation(),
            temperature=0.5,
            max_tokens=150,
            frequency_penalty=0.2,
            presence_penalty=0.2,
            stop=["\n\n", "You:"]
        )
        
        answer = response['choices'][0]['message']['content']
        self.add_message("bot", answer)
        return answer

    def clear_chat(self):
        session.pop('conversation', None)
        session.pop('session_id', None)

service = MasbotService()
