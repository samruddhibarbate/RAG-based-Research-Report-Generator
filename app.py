import io
import re
import streamlit as st
from reportlab.pdfgen import canvas
from reportlab.lib import colors
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, HRFlowable
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle

from pdf_utils import extract_pages_from_pdf, split_pages_into_chunks
from rag import index_documents, retrieve, clear_database
from report_generator import generate_report, answer_question

# --------------------------------------------------
# PAGE CONFIG
# --------------------------------------------------
st.set_page_config(
    page_title="RAG Research Report Generator",
    page_icon="📄",
    layout="wide"
)

# --------------------------------------------------
# MINIMAL CUSTOM COLOR STYLE
# --------------------------------------------------
st.markdown(
    """
    <style>
    /* Primary Forest Green Buttons */
    .stButton>button {
        background-color: #007A52 !important;
        color: white !important;
        border: none !important;
        border-radius: 6px !important;
        padding: 8px 16px !important;
        font-weight: 500 !important;
    }
    .stButton>button:hover {
        background-color: #009966 !important;
    }
    
    /* Gold Download Buttons */
    .stDownloadButton>button {
        background-color: #D4AF37 !important;
        color: #1E2E24 !important;
        border: 1px solid #C59B27 !important;
        border-radius: 6px !important;
        padding: 8px 16px !important;
        font-weight: 600 !important;
    }
    .stDownloadButton>button:hover {
        background-color: #E6C24A !important;
    }
    
    /* Accent Headers */
    h1, h2, h3 {
        color: #007A52 !important;
    }
    </style>
    """,
    unsafe_allow_html=True
)

# --------------------------------------------------
# PDF EXPORT GENERATOR UTILITY (ReportLab)
# --------------------------------------------------
def markdown_to_html(text):
    """
    Escape XML/HTML characters and format standard bold/italic tags for ReportLab compatibility.
    """
    text = text.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
    text = re.sub(r'\*\*(.*?)\*\*', r'<b>\1</b>', text)
    text = re.sub(r'\*(.*?)\*', r'<i>\1</i>', text)
    text = text.replace("&lt;b&gt;", "<b>").replace("&lt;/b&gt;", "</b>")
    text = text.replace("&lt;i&gt;", "<i>").replace("&lt;/i&gt;", "</i>")
    return text

class NumberedCanvas(canvas.Canvas):
    """
    Custom canvas to render professional headers and running page footers.
    """
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        
    def showPage(self):
        self.saveState()
        width, height = self._pagesize
        
        # Draw running headers and footers starting from page 2
        if self._pageNumber > 1:
            # Running Header
            self.setFont("Helvetica-Bold", 8)
            self.setFillColor(colors.HexColor("#7F8C8D"))
            self.drawString(54, height - 42, "RAG RESEARCH REPORT GENERATOR")
            self.setStrokeColor(colors.HexColor("#BDC3C7"))
            self.setLineWidth(0.5)
            self.line(54, height - 50, width - 54, height - 50)
            
            # Running Footer
            self.line(54, 55, width - 54, 55)
            self.setFont("Helvetica", 9)
            self.drawString(54, 40, "Confidential - For Internal Use Only")
            page_text = f"Page {self._pageNumber}"
            self.drawRightString(width - 54, 40, page_text)
            
        self.restoreState()
        super().showPage()

def build_pdf_from_markdown(markdown_text):
    """
    Parse a Markdown string and generate a highly styled PDF in-memory.
    """
    pdf_buffer = io.BytesIO()
    doc = SimpleDocTemplate(
        pdf_buffer,
        rightMargin=54,
        leftMargin=54,
        topMargin=72,
        bottomMargin=72
    )
    
    styles = getSampleStyleSheet()
    forest_green = colors.HexColor("#00563B")
    charcoal = colors.HexColor("#2C3E50")
    
    title_style = ParagraphStyle(
        'PDFTitle',
        parent=styles['Heading1'],
        fontName='Helvetica-Bold',
        fontSize=22,
        leading=26,
        textColor=forest_green,
        spaceAfter=15,
        alignment=1
    )
    
    h1_style = ParagraphStyle(
        'PDFH1',
        parent=styles['Heading2'],
        fontName='Helvetica-Bold',
        fontSize=15,
        leading=19,
        textColor=forest_green,
        spaceBefore=16,
        spaceAfter=6,
        keepWithNext=True
    )
    
    h2_style = ParagraphStyle(
        'PDFH2',
        parent=styles['Heading3'],
        fontName='Helvetica-Bold',
        fontSize=11,
        leading=15,
        textColor=charcoal,
        spaceBefore=10,
        spaceAfter=4,
        keepWithNext=True
    )
    
    body_style = ParagraphStyle(
        'PDFBody',
        parent=styles['Normal'],
        fontName='Helvetica',
        fontSize=10,
        leading=14.5,
        textColor=colors.HexColor("#2E2E2E"),
        spaceAfter=8
    )
    
    bullet_style = ParagraphStyle(
        'PDFBullet',
        parent=styles['Normal'],
        fontName='Helvetica',
        fontSize=10,
        leading=14.5,
        textColor=colors.HexColor("#2E2E2E"),
        leftIndent=15,
        firstLineIndent=-10,
        spaceAfter=4
    )
    
    story = []
    
    # Title / Banner
    story.append(Paragraph("AI-GENERATED INVESTMENT RESEARCH REPORT", title_style))
    story.append(Spacer(1, 10))
    story.append(Paragraph("<i>Synthesized by RAG Research Engine & Llama 3.3</i>", ParagraphStyle('Sub', parent=body_style, alignment=1, spaceAfter=15)))
    story.append(HRFlowable(width="100%", thickness=1.5, color=forest_green, spaceBefore=5, spaceAfter=20))
    
    lines = markdown_text.split("\n")
    for line in lines:
        line = line.strip()
        if not line:
            continue
            
        if line.startswith("# "):
            title = line[2:].strip()
            story.append(Paragraph(markdown_to_html(title), h1_style))
        elif line.startswith("## "):
            title = line[3:].strip()
            story.append(Paragraph(markdown_to_html(title), h2_style))
        elif line.startswith("### "):
            title = line[4:].strip()
            story.append(Paragraph(markdown_to_html(title), h2_style))
        elif line.startswith("- ") or line.startswith("* "):
            bullet_text = line[2:].strip()
            bullet_html = f"&bull; {markdown_to_html(bullet_text)}"
            story.append(Paragraph(bullet_html, bullet_style))
        else:
            if line.startswith("**") and line.endswith("**") and len(line) < 100:
                bold_title = line.replace("**", "").strip()
                story.append(Paragraph(markdown_to_html(bold_title), h2_style))
            else:
                story.append(Paragraph(markdown_to_html(line), body_style))
                
    doc.build(story, canvasmaker=NumberedCanvas)
    pdf_buffer.seek(0)
    return pdf_buffer.getvalue()

# --------------------------------------------------
# APP INITIALIZATION
# --------------------------------------------------
if "processed_files" not in st.session_state:
    st.session_state["processed_files"] = []
if "qa_history" not in st.session_state:
    st.session_state["qa_history"] = []

# --------------------------------------------------
# HEADER
# --------------------------------------------------
st.title("RAG Research Report Generator")
st.write("Upload PDF reports, index their contents, generate research reports, and ask follow-up questions.")

# --------------------------------------------------
# DOCUMENT UPLOAD & SYNC
# --------------------------------------------------
st.subheader("Document Upload")
uploaded_files = st.file_uploader(
    "Upload PDF documents to index:",
    type=["pdf"],
    accept_multiple_files=True,
    label_visibility="collapsed"
)

# Sync uploader to vector DB
uploaded_names = [f.name for f in uploaded_files] if uploaded_files else []
if set(uploaded_names) != set(st.session_state["processed_files"]):
    clear_database()
    if uploaded_files:
        all_chunks = []
        total_pages = 0
        with st.spinner("Extracting text and indexing PDFs..."):
            for pdf in uploaded_files:
                pages = extract_pages_from_pdf(pdf)
                total_pages += len(pages)
                chunks = split_pages_into_chunks(pages)
                all_chunks.extend(chunks)
            if all_chunks:
                index_documents(all_chunks)
        st.session_state["total_chunks"] = len(all_chunks)
        st.session_state["total_pages"] = total_pages
        st.success("Documents successfully indexed!")
    else:
        st.session_state["total_chunks"] = 0
        st.session_state["total_pages"] = 0
        
    st.session_state["processed_files"] = uploaded_names
    # Reset old state
    if "report" in st.session_state:
        del st.session_state["report"]
    if "sources" in st.session_state:
        del st.session_state["sources"]
    st.session_state["qa_history"] = []

# Dashboard Metrics
if st.session_state["processed_files"]:
    col_m1, col_m2, col_m3, col_m4 = st.columns([1, 1, 1, 1])
    with col_m1:
        st.metric("Files Uploaded", len(st.session_state["processed_files"]))
    with col_m2:
        st.metric("Pages Processed", st.session_state.get("total_pages", 0))
    with col_m3:
        st.metric("Vector Chunks", st.session_state.get("total_chunks", 0))
    with col_m4:
        st.write("")
        if st.button("Clear Database"):
            clear_database()
            st.session_state["processed_files"] = []
            st.session_state["total_chunks"] = 0
            st.session_state["total_pages"] = 0
            if "report" in st.session_state:
                del st.session_state["report"]
            if "sources" in st.session_state:
                del st.session_state["sources"]
            st.session_state["qa_history"] = []
            st.toast("Database cleared!")
            st.rerun()

st.divider()

# --------------------------------------------------
# REPORT GENERATOR
# --------------------------------------------------
st.subheader("Report Generator")

if not st.session_state["processed_files"]:
    st.info("Upload PDF documents above to enable report generation.")
else:
    if st.button("Generate Report"):
        with st.spinner("Generating research report using Groq Llama 3..."):
            # Retrieve context
            retrieved_chunks = retrieve(
                "Executive Summary, Company Profile, Market Trends, SWOT Analysis, Key Risks, Opportunities, Insights",
                top_k=15
            )
            
            # Format context
            formatted_context = ""
            for i, chunk in enumerate(retrieved_chunks, 1):
                formatted_context += f"--- Document Source {i}: {chunk['source']} (Page {chunk['page_num']}) ---\n{chunk['text']}\n\n"
            
            # Generate report
            report = generate_report(formatted_context)
            
            # Store in session state
            st.session_state["report"] = report
            st.session_state["sources"] = retrieved_chunks
        st.success("Report successfully generated!")

    # Display report and download button if available
    if "report" in st.session_state:
        # Download PDF button
        pdf_bytes = build_pdf_from_markdown(st.session_state["report"])
        st.download_button(
            label="Download PDF Report",
            data=pdf_bytes,
            file_name="research_report.pdf",
            mime="application/pdf"
        )
        
        st.markdown(st.session_state["report"])
        
        # Display citations
        st.write("---")
        st.write("### References & Citations")
        for idx, source in enumerate(st.session_state["sources"], 1):
            with st.expander(f"Reference {idx}: {source['source']} (Page {source['page_num']})"):
                st.write(source["text"])

st.divider()

# --------------------------------------------------
# INTERACTIVE Q&A
# --------------------------------------------------
st.subheader("Interactive Q&A")

if not st.session_state["processed_files"]:
    st.info("Upload PDF documents above to ask questions.")
else:
    # Display chat log
    for q, a, sources in st.session_state["qa_history"]:
        st.write(f"**Question:** {q}")
        st.write(f"**Answer:** {a}")
        with st.expander("Show Answer Citations"):
            for idx, src in enumerate(sources, 1):
                st.write(f"**Source {idx}:** {src['source']} (Page {src['page_num']})")
                st.caption(src["text"])
        st.write("---")
        
    # Input box
    with st.form("qa_form", clear_on_submit=True):
        user_question = st.text_input("Ask a question about the documents:")
        submit_btn = st.form_submit_button("Ask Analyst")
        
        if submit_btn and user_question.strip():
            with st.spinner("Retrieving context and answering..."):
                q_chunks = retrieve(user_question, top_k=5)
                q_context = ""
                for i, chunk in enumerate(q_chunks, 1):
                    q_context += f"--- Document Source {i}: {chunk['source']} (Page {chunk['page_num']}) ---\n{chunk['text']}\n\n"
                answer = answer_question(user_question, q_context)
                st.session_state["qa_history"].append((user_question, answer, q_chunks))
            st.rerun()

