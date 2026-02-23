# PythonAIAgentFromScratch - My Local Legal Research Agent

Hey, I'm Dennis from Philly.  
This is my first attempt at an AI Agent. I built this because I wanted a **private, free, offline-capable** legal research helper that doesn't send my questions to OpenAI/Claude/Anthropic or cost anything all while learning 
Started as a scratch project to mess around with LangChain + Ollama + local PDFs → now it's actually useful for looking up Constitution information, landmark Supreme Court cases, and Brandenburg-type questions(just something i found about free speech to prove it will handle case law/supreme court decisions) without hallucinating nonsense.

Right now it knows the US Constitution + a few key Supreme Court opinions (like Brandenburg v. Ohio) really well because they're loaded as PDFs. For anything newer or outside those docs, it falls back to DuckDuckGo web search or Wikipedia.

## What it can do (as of Feb 2026)

- Answer questions about the Constitution text/amendments with **exact quotes** from the PDF
- Explain holdings/tests from cases like Brandenburg v. Ohio (imminent lawless action test)
- Cite sources properly (PDF name + approximate page)
- Use web search for recent cases/news (e.g. 2024–2026 free speech rulings)
- Use Wikipedia for quick background
- Save research summaries to a text file
- Runs 100% locally with Ollama (no API keys needed except if you add paid models later)

## Current status / updates log

**Feb 2026 – Got it working!**
- Switched to persistent FAISS index so embeddings don't re-compute every time
- Added strict RAG tool that only answers from my pdf_sources folder
- Integrated RAG as a proper tool into the main agent
- Agent now smart about when to use local PDFs vs web/Wiki
- Structured JSON output with topic/summary/sources/tools_used
- Using qwen2.5:14b (slow but accurate on my i9 laptop)

**Next things I'm planning**
- Switch to qwen2.5:7b or llama3.2:3b for way faster responses
- Add more Supreme Court PDFs (Tinker, Schenck, Texas v. Johnson, Counterman v. Colorado, etc.)
- Maybe a tiny Gradio web UI so I don't have to use terminal
- Better citation formatting (full case name + year when possible)
- Conversation memory so it remembers what we talked about earlier

## How to set it up (Windows / my setup)

git clone <your-repo-url>   # or skip if you made it manually
cd legal_agent
text2. Create & activate virtual environment
python -m venv venv
.\venv\Scripts\activate
text3. Install requirements
pip install -r requirements.txt
pip install langchain-classic     # needed for the agent imports
text(requirements.txt should have langchain, langchain-community, langchain-ollama, pydantic, duckduckgo-search, wikipedia, python-dotenv, etc.)

4. Install Ollama & pull the model
- Download Ollama from https://ollama.com
- Run in a separate terminal:
ollama pull qwen2.5:14b
ollama run qwen2.5:14b
text(leave it running)

5. Put your PDFs in the right folder
- Create folder called `pdf_sources` next to main.py
- Drop PDFs there (US_Constitution.pdf, Brandenburg_v_Ohio_395_US_444.pdf, etc.)

6. Build the FAISS index (only need to do once, or when you add new PDFs)
python test_rag_simple.py
text→ Wait 1–5 min first time (creates `faiss_index_legal_docs` folder)

7. Run the agent!
python main.py
textType questions like:
- What is the exact text of the First Amendment?
- Explain the imminent lawless action test from Brandenburg
- What are recent free speech cases in 2025–2026?
- Summarize Texas v. Johnson and save it to file

Type `quit` to exit.

## Files in here

- ## Files in here

- `main.py`                    → The main paralegal research agent (interactive terminal interface)
- `tools.py`                   → All tools: web search, Wikipedia, file save, and local legal RAG
- `build_legal_rag_index.py`   → Builds/updates the FAISS vector index from PDFs in `pdf_sources/`
- `test_load_all.py`           → Validates loading of all PDFs (page counts, previews, keyword search)
- `test_pdf_loader.py`         → Detailed test loader for a single PDF file
- `requirements.txt`           → Python dependencies
- `.gitignore`                 → Prevents committing large/rebuildable files
- `pdf_sources/`               → Folder with demo PDFs (included so you can test immediately):
  - `US_Constitution.pdf`
  - `Brandenburg_v_Ohio_395_US_444.pdf`
- `faiss_index_legal_docs/`    → Auto-created FAISS index (do **not** commit — rebuild with build script)

## Tips / things I learned

- qwen2.5:14b is accurate but slow on CPU → smaller model coming soon maybe this was to prove i could acaully build something and read docs without having to vibe code it rely heavily on LLM's like chatgpt ect...
- If it says "No relevant information in the primary legal documents" → means it's not in your PDFs (good — no hallucination) Realized what a hallucination not just is by why and how to get around it.
- Verbose output shows which tools it called — super helpful for debugging
- Add more PDFs → re-run `test_rag_simple.py` to update the index
- more PDFs can be added 
Feel free to fork this or steal ideas — My first agent.

- I am not a lawyer not even close!!!

– Dennis, Philladelphia area, Feb 2026 dselfinger.dev@gmail.com