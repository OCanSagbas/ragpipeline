import os
import google.generativeai as genai

genai.configure(api_key=os.getenv("GEMINI_API_KEY"))

model = genai.GenerativeModel("gemini-2.5-flash")


def generate_answer(question, contexts):
    context_text = "\n\n".join(contexts)

    prompt = f"""
Aşağıdaki bağlama göre soruyu cevapla.
Sadece verilen bilgiyi kullan. Tahmin yapma.

Bağlam:
{context_text}

Soru:
{question}

Cevap:
"""

    response = model.generate_content(prompt)

    return response.text