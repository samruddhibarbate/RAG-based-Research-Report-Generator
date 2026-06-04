from pypdf import PdfReader


def extract_pages_from_pdf(pdf_file):
    """
    Extract text from uploaded PDF, page by page.
    Returns a list of dicts: [{"text": page_text, "page_num": i+1, "source": filename}]
    """
    reader = PdfReader(pdf_file)
    pages = []
    
    filename = getattr(pdf_file, "name", "Unknown Document")
    
    for i, page in enumerate(reader.pages):
        page_text = page.extract_text()
        if page_text and page_text.strip():
            pages.append({
                "text": page_text,
                "page_num": i + 1,
                "source": filename
            })
            
    return pages


def split_pages_into_chunks(pages, chunk_size=1000, overlap=200):
    """
    Split pages into chunks while keeping track of page number and source filename.
    """
    chunks = []
    
    for page in pages:
        text = page["text"]
        page_num = page["page_num"]
        source = page["source"]
        
        start = 0
        while start < len(text):
            end = start + chunk_size
            # Try to align chunk end with a space to avoid cutting words in half
            if end < len(text):
                # Search backwards for a space within the last 30 characters
                space_idx = text.rfind(" ", end - 30, end)
                if space_idx != -1:
                    end = space_idx
            
            chunk_text = text[start:end].strip()
            if chunk_text:
                chunks.append({
                    "text": chunk_text,
                    "page_num": page_num,
                    "source": source
                })
            
            start = end - overlap
            if start < 0 or start >= len(text):
                break
                
    return chunks