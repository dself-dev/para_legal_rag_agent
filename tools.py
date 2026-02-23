"""
tools.py
========

Defines all custom tools used by the paralegal research agent.
Includes:
- Save to text file
- Web search (DuckDuckGo)
- Wikipedia lookup
- Local RAG search over Constitution & Supreme Court PDFs

All tools are wrapped as LangChain Tool objects for agent compatibility.
"""

# ── Standard imports ───────────────────────────────────────────────────────
from datetime import datetime
import os

# ── LangChain tool & utility imports ───────────────────────────────────────
from langchain_community.tools import WikipediaQueryRun, DuckDuckGoSearchRun
from langchain_community.utilities import WikipediaAPIWrapper
from langchain_core.tools import Tool

# ── Save tool: writes research output to a text file ───────────────────────
def save_to_txt(data: str, filename: str = "research_output.txt") -> str:
    """
    Appends timestamped research data to a text file.
    
    Args:
        data: The content to save (usually a summary or full response)
        filename: Output file (defaults to research_output.txt)
    
    Returns:
        Confirmation message with filename
    """
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    formatted_text = f"--- Research Output ---\nTimestamp: {timestamp}\n\n{data}\n\n"

    with open(filename, "a", encoding="utf-8") as f:
        f.write(formatted_text)
    
    return f"Data successfully saved to {filename}"

save_tool = Tool(
    name="save_text_to_file",
    func=save_to_txt,
    description="Saves structured research data or summaries to a text file. Use when the user asks to save output."
)

# ── Web search tool: DuckDuckGo ────────────────────────────────────────────
search = DuckDuckGoSearchRun()
search_tool = Tool(
    name="search",
    func=search.run,
    description="Performs a general web search using DuckDuckGo. Use for recent news, statutes, or developments not in local documents."
)

# ── Wikipedia tool: quick background summaries ─────────────────────────────
api_wrapper = WikipediaAPIWrapper(
    top_k_results=1,                # Limit to best match
    doc_content_chars_max=100       # Keep summaries short
)
wiki_tool = WikipediaQueryRun(api_wrapper=api_wrapper)

# ── Local RAG tool: searches Constitution & Supreme Court PDFs ─────────────
# Imports specific to the RAG implementation
from langchain_community.vectorstores import FAISS
from langchain_ollama import OllamaEmbeddings, ChatOllama
from langchain_core.prompts import PromptTemplate
from langchain_core.documents import Document

# Configuration (matches test_rag_simple.py)
LLM_MODEL = "qwen2.5:14b"           # LLM used for embeddings & generation
INDEX_PATH = "faiss_index_legal_docs"  # Persistent FAISS index folder

# Load FAISS vector store once on module import (fast reloads)
try:
    embeddings = OllamaEmbeddings(model=LLM_MODEL)
    vectorstore = FAISS.load_local(
        INDEX_PATH,
        embeddings=embeddings,
        allow_dangerous_deserialization=True  # Required for recent FAISS versions
    )
    print("Legal RAG index loaded successfully.")
except Exception as e:
    print(f"Warning: Could not load FAISS index: {e}")
    print("Run test_rag_simple.py first to create faiss_index_legal_docs/")
    vectorstore = None  # Graceful fallback in tool function

# LLM instance for RAG generation
llm = ChatOllama(model=LLM_MODEL, temperature=0.1)

# Strict prompt to prevent hallucination
RAG_PROMPT = PromptTemplate.from_template("""
You are a precise legal research assistant. Answer using **only** the provided context.
If the context does not contain the answer, say: "No relevant information in the primary legal documents."
Quote exact text when possible and cite source + approximate page.

Context:
{context}

Question: {question}

Concise answer with citations:
""")

def legal_rag_search(question: str) -> str:
    """
    Retrieves relevant chunks from Constitution & Supreme Court PDFs,
    generates a grounded answer, and includes source citations.
    
    Args:
        question: The user's legal research query
    
    Returns:
        Formatted answer string with citations (or error message)
    """
    if vectorstore is None:
        return "Legal document index is not available. Please ensure the FAISS index was created."

    # Retrieve top 5 most relevant chunks
    retriever = vectorstore.as_retriever(search_kwargs={"k": 5})
    docs: list[Document] = retriever.invoke(question)

    if not docs:
        return "No relevant passages found in the Constitution or Supreme Court opinions."

    # Build context with source metadata
    context_blocks = []
    sources = []
    for doc in docs:
        source_name = os.path.basename(doc.metadata["source"])
        page = doc.metadata.get("page", "?")
        context_blocks.append(f"From {source_name} (page ~{page}):\n{doc.page_content}")
        sources.append(f"{source_name} (p. ~{page})")

    context_str = "\n───\n".join(context_blocks)

    # Generate answer using strict prompt
    chain_input = {"context": context_str, "question": question}
    response = llm.invoke(RAG_PROMPT.format(**chain_input))

    answer = response.content.strip()
    sources_str = "\n".join(f"- {s}" for s in set(sources))  # Deduplicate sources

    return f"{answer}\n\nSources:\n{sources_str}"

# Wrap as LangChain Tool for agent use
legal_rag_tool = Tool(
    name="search_constitution_and_supreme_court_opinions",
    func=legal_rag_search,
    description=(
        "Searches the US Constitution and selected landmark Supreme Court opinions "
        "for exact text, amendments, tests, holdings, and reasoning. "
        "Use this tool for primary source questions, direct quotes, or constitutional interpretation. "
        "Very reliable for in-scope legal text from the loaded PDFs; do NOT use for current events, recent cases, "
        "or statutes not included in the documents."
    ),
)