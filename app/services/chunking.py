import re

def split_sentences(text):
    # basit sentence split
    return re.split(r'(?<=[.!?])\s+', text)


def chunk_pages(pages, max_chars=2000, start_page=4):
    chunks = []

    for page in pages:
        page_number = page["page_number"]

        if page_number < start_page:
            continue

        sentences = split_sentences(page["text"])

        current_chunk = ""
        chunk_index = 0

        for sentence in sentences:
            # chunk dolacak mı?
            if len(current_chunk) + len(sentence) > max_chars:

                if len(current_chunk.split()) >= 20:
                    chunks.append({
                        "text": current_chunk.strip(),
                        "page_number": page_number,
                        "chunk_index": chunk_index
                    })
                    chunk_index += 1

                # 👉 overlap = son cümle
                current_chunk = current_chunk.split(".")[-1] + ". "

            current_chunk += sentence + " "

        # son chunk
        if current_chunk and len(current_chunk.split()) >= 20:
            chunks.append({
                "text": current_chunk.strip(),
                "page_number": page_number,
                "chunk_index": chunk_index
            })

    return chunks