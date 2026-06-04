import os
from groq import Groq
from dotenv import load_dotenv

load_dotenv()

# Initialize Groq client
client = Groq(api_key=os.getenv("GROQ_API_KEY"))

# Use the latest active Llama 3.3 model as primary, fall back if needed
PRIMARY_MODEL = "llama-3.3-70b-versatile"
FALLBACK_MODEL = "llama-3.1-8b-instant"


def call_groq_api(messages, temperature=0.3):
    """
    Helper to execute a Groq chat completion call with fallback.
    """
    try:
        response = client.chat.completions.create(
            model=PRIMARY_MODEL,
            messages=messages,
            temperature=temperature
        )
        return response.choices[0].message.content
    except Exception as e:
        print(f"Error calling {PRIMARY_MODEL}: {e}. Trying fallback model {FALLBACK_MODEL}...")
        try:
            response = client.chat.completions.create(
                model=FALLBACK_MODEL,
                messages=messages,
                temperature=temperature
            )
            return response.choices[0].message.content
        except Exception as fallback_err:
            raise Exception(f"Failed to query Groq API: {fallback_err}")


def generate_report(context):
    """
    Generates a structured research report based on the provided document context.
    The response starts directly with the report content.
    """
    system_prompt = (
        "You are a senior investment and research analyst. "
        "Your task is to generate a comprehensive, professional, and analytical research report. "
        "You must respond ONLY with the report content. Do not include any introductory remarks, "
        "conversational filler, or concluding notes. Begin directly with the first heading."
    )
    
    user_prompt = f"""
Using the document context provided below, create a structured research report.
Your report MUST contain the following sections exactly, using clean Markdown headings:

# Executive Summary
[Provide a concise executive-level summary of the findings]

# Company Overview
[Provide an overview of the company, its core operations, and structure]

# Market Analysis
[Analyze the industry, market share, trends, and landscape]

# SWOT Analysis
[Detail Strengths, Weaknesses, Opportunities, and Threats in a clear bulleted format]

# Key Risks
[Detail the major regulatory, financial, operational, or macro risks]

# Key Opportunities
[Detail the strategic growth opportunities and market expansion paths]

# Important Insights
[Highlight critical analytical observations, strategic takeaways, and data-driven insights]

---
Citing Sources:
In your text, make sure to cite relevant sources and page numbers where appropriate, e.g. (Source: filename, Page X). 
Use only the information present in the document context below. Do not make up facts or use external knowledge.

DOCUMENT CONTEXT:
{context}
"""

    messages = [
        {"role": "system", "content": system_prompt},
        {"role": "user", "content": user_prompt}
    ]
    
    return call_groq_api(messages, temperature=0.3)


def answer_question(question, context):
    """
    Answers a follow-up user question based strictly on the document context, citing sources.
    """
    system_prompt = (
        "You are a helpful and precise research assistant. "
        "Answer the user's question using ONLY the provided document context. "
        "Cite the document name and page number in your answer (e.g. Source: filename, Page X) "
        "wherever you extract information. If the context does not contain the answer, "
        "politely state that you cannot find the answer in the uploaded documents."
    )
    
    user_prompt = f"""
DOCUMENT CONTEXT:
{context}

QUESTION:
{question}
"""

    messages = [
        {"role": "system", "content": system_prompt},
        {"role": "user", "content": user_prompt}
    ]
    
    return call_groq_api(messages, temperature=0.2)