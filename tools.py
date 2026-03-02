from datetime import datetime
import os

from langchain_community.tools import WikipediaQueryRun, DuckDuckGoSearchRun
from langchain_community.utilities import WikipediaAPIWrapper
from langchain_core.tools import Tool

def save_to_txt(data: str, filename: str = "research_output.txt") -> str:
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    text = f"--- Saved {timestamp} ---\n{data}\n\n"
    with open(filename, "a", encoding="utf-8") as f:
        f.write(text)
    return f"saved to {filename}"

save_tool = Tool(name="save_text_to_file", func=save_to_txt, description="save summary when user asks")

search = DuckDuckGoSearchRun()
search_tool = Tool(name="search", func=search.run, description="web search for recent stuff")

api_wrapper = WikipediaAPIWrapper(top_k_results=1, doc_content_chars_max=100)
wiki_tool = WikipediaQueryRun(api_wrapper=api_wrapper)

from langchain_community.vectorstores import FAISS
from langchain_ollama import OllamaEmbeddings, ChatOllama
from langchain_core.prompts import PromptTemplate

LLM_MODEL = "qwen2.5:14b"
RAG_PROMPT = PromptTemplate.from_template("""
Only use this context. No guessing.
If nothing matches say "No relevant info in primary documents."
Quote exact parts + source.

Context:
{context}

Question: {question}

Short answer + citations:
""")

llm = ChatOllama(model=LLM_MODEL, temperature=0.1)

# my federal rag (the old one i already had)
US_INDEX = "faiss_index_legal_docs"
try:
    emb = OllamaEmbeddings(model=LLM_MODEL)
    us_vs = FAISS.load_local(US_INDEX, embeddings=emb, allow_dangerous_deserialization=True)
    print("federal index loaded")
except:
    us_vs = None

def federal_rag_search(q: str) -> str:
    if us_vs is None: return "federal index missing"
    docs = us_vs.as_retriever(search_kwargs={"k": 5}).invoke(q)
    if not docs: return "nothing found in federal docs"
    blocks = [f"From {os.path.basename(d.metadata['source'])}:\n{d.page_content}" for d in docs]
    ctx = "\n───\n".join(blocks)
    resp = llm.invoke(RAG_PROMPT.format(context=ctx, question=q))
    return resp.content.strip()

federal_rag_tool = Tool(name="search_constitution_and_supreme_court_opinions", func=federal_rag_search, description="federal/US Constitution + SCOTUS opinions")

# my pa rag - only use chunks from actual Constitution PDFs so statutes don't mix in
PA_INDEX = "faiss_index_pa_legal"
try:
    pa_emb = OllamaEmbeddings(model=LLM_MODEL)
    pa_vs = FAISS.load_local(PA_INDEX, embeddings=pa_emb, allow_dangerous_deserialization=True)
    print("PA index loaded successfully!")
except:
    pa_vs = None

def pa_rag_search(q: str) -> str:
    if pa_vs is None: 
        return "PA index not built yet"
    
    retriever = pa_vs.as_retriever(search_kwargs={"k": 10})
    docs = retriever.invoke(q)
    
    # only keep chunks from actual Constitution PDFs if query is about Constitution
    if "constitution" in q.lower():
        docs = [
            d for d in docs 
            if any(word in os.path.basename(d.metadata.get('source', '')).lower() 
                   for word in ['constitution', 'declaration', 'pa_constitution'])
        ]
    
    if not docs: 
        return "No relevant info in primary documents"
    
    blocks = [f"From {os.path.basename(d.metadata.get('source','unknown.md'))}:\n{d.page_content}" for d in docs]
    ctx = "\n───\n".join(blocks)
    
    pa_prompt = PromptTemplate.from_template("""
You are a strict legal quote extractor. Use ONLY the Pennsylvania Constitution text.

Rules (follow exactly):
- Copy the text VERBATIM. Do not change a single word.
- Do NOT combine with statutes, ordinances, regulations, or case law.
- If the question is about the Constitution, ignore anything that mentions "ordinance", "statute", "code", "law", or "regulation".
- If nothing in the context is from the actual Constitution, reply with exactly: "No relevant info in primary documents."

Context:
{context}

Question: {question}

Answer format:
The Pennsylvania Constitution, Article I, Section XX states: "exact quote here."
""")
    
    resp = llm.invoke(pa_prompt.format(context=ctx, question=q))
    return resp.content.strip()

pa_rag_tool = Tool(
    name="search_pennsylvania_statutes_and_constitution",
    func=pa_rag_search,
    description="PA Constitution + statutes — use first for anything Pennsylvania-related"
)






# from datetime import datetime
# import os

# from langchain_community.tools import WikipediaQueryRun, DuckDuckGoSearchRun
# from langchain_community.utilities import WikipediaAPIWrapper
# from langchain_core.tools import Tool

# def save_to_txt(data: str, filename: str = "research_output.txt") -> str:
#     timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
#     text = f"--- Saved {timestamp} ---\n{data}\n\n"
#     with open(filename, "a", encoding="utf-8") as f:
#         f.write(text)
#     return f"saved to {filename}"

# save_tool = Tool(name="save_text_to_file", func=save_to_txt, description="save summary when user asks")

# search = DuckDuckGoSearchRun()
# search_tool = Tool(name="search", func=search.run, description="web search for recent stuff")

# api_wrapper = WikipediaAPIWrapper(top_k_results=1, doc_content_chars_max=100)
# wiki_tool = WikipediaQueryRun(api_wrapper=api_wrapper)

# from langchain_community.vectorstores import FAISS
# from langchain_ollama import OllamaEmbeddings, ChatOllama
# from langchain_core.prompts import PromptTemplate

# LLM_MODEL = "qwen2.5:14b"
# RAG_PROMPT = PromptTemplate.from_template("""
# Only use this context. No guessing.
# If nothing matches say "No relevant info in primary documents."
# Quote exact parts + source.

# Context:
# {context}

# Question: {question}

# Short answer + citations:
# """)

# llm = ChatOllama(model=LLM_MODEL, temperature=0.1)

# # my federal rag (the old one i already had)
# US_INDEX = "faiss_index_legal_docs"
# try:
#     emb = OllamaEmbeddings(model=LLM_MODEL)
#     us_vs = FAISS.load_local(US_INDEX, embeddings=emb, allow_dangerous_deserialization=True)
#     print("federal index loaded")
# except:
#     us_vs = None

# def federal_rag_search(q: str) -> str:
#     if us_vs is None: return "federal index missing"
#     docs = us_vs.as_retriever(search_kwargs={"k": 5}).invoke(q)
#     if not docs: return "nothing found in federal docs"
#     blocks = [f"From {os.path.basename(d.metadata['source'])}:\n{d.page_content}" for d in docs]
#     ctx = "\n───\n".join(blocks)
#     resp = llm.invoke(RAG_PROMPT.format(context=ctx, question=q))
#     return resp.content.strip()

# federal_rag_tool = Tool(name="search_constitution_and_supreme_court_opinions", func=federal_rag_search, description="federal/US Constitution + SCOTUS opinions")

# # my pa rag - only use chunks from actual Constitution PDFs so statutes don't mix in
# PA_INDEX = "faiss_index_pa_legal"
# try:
#     pa_emb = OllamaEmbeddings(model=LLM_MODEL)
#     pa_vs = FAISS.load_local(PA_INDEX, embeddings=pa_emb, allow_dangerous_deserialization=True)
#     print("PA index loaded successfully!")
# except:
#     pa_vs = None

# def pa_rag_search(q: str) -> str:
#     if pa_vs is None: 
#         return "PA index not built yet"
    
#     retriever = pa_vs.as_retriever(search_kwargs={"k": 10})
#     docs = retriever.invoke(q)
    
#     # only keep chunks from actual Constitution PDFs
#     docs = [
#         d for d in docs 
#         if any(word in os.path.basename(d.metadata.get('source', '')).lower() 
#                for word in ['constitution', 'declaration', 'pa_constitution'])
#     ]
    
#     if not docs: 
#         return "No relevant info in primary documents"
    
#     blocks = [f"From {os.path.basename(d.metadata.get('source','unknown.md'))}:\n{d.page_content}" for d in docs]
#     ctx = "\n───\n".join(blocks)
    
#     pa_prompt = PromptTemplate.from_template("""
# You are a strict legal quote extractor. Use ONLY the Pennsylvania Constitution text.

# Rules (follow exactly):
# - Copy the text VERBATIM. Do not change a single word.
# - Do NOT combine with statutes, ordinances, regulations, or case law.
# - If the question is about the Constitution, ignore anything that mentions "ordinance", "statute", "code", "law", or "regulation".
# - If nothing in the context is from the actual Constitution, reply with exactly: "No relevant info in primary documents."

# Context:
# {context}

# Question: {question}

# Answer format:
# The Pennsylvania Constitution, Article I, Section XX states: "exact quote here."
# """)
    
#     resp = llm.invoke(pa_prompt.format(context=ctx, question=q))
#     return resp.content.strip()

# pa_rag_tool = Tool(
#     name="search_pennsylvania_statutes_and_constitution",
#     func=pa_rag_search,
#     description="PA Constitution + statutes — use first for anything Pennsylvania-related"
# )