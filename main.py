# """
# Paralegal Research Agent
# =======================

# A local, privacy-focused legal research assistant built with LangChain, Ollama, and FAISS.
# Specializes in US constitutional law and landmark Supreme Court cases using offline RAG over loaded PDFs.
# Falls back to web search (DuckDuckGo) and Wikipedia for recent developments or background.

# Features:
# - Strict context-only answers from primary legal documents (no hallucination on in-scope questions)
# - Tool-calling agent with prioritized local RAG usage
# - Structured JSON output (Pydantic-validated)
# - Fully offline-capable core (except optional web/Wiki tools)
# - Runs on consumer hardware (tested with qwen2.5:14b on CPU)

# Author: Dennis (Philadelphia, PA)
# Last updated: February 2026
# """

# # ── Standard library & environment ────────────────────────────────────────
# from dotenv import load_dotenv
# import os

# # ── LangChain & related imports ────────────────────────────────────────────
# from pydantic import BaseModel
# from langchain_ollama import ChatOllama
# from langchain_core.prompts import ChatPromptTemplate
# from langchain_core.output_parsers import PydanticOutputParser
# from langchain_classic.agents import create_tool_calling_agent, AgentExecutor

# # ── Custom tools (local RAG + web/Wiki/save) ───────────────────────────────
# from tools import (
#     search_tool,          # DuckDuckGo web search
#     wiki_tool,            # Wikipedia summaries
#     save_tool,            # Save output to text file
#     legal_rag_tool        # Primary offline RAG over Constitution & SCOTUS opinions
# )

# # Load environment variables (if any — currently not required for local setup)
# load_dotenv()

# # ── Structured output schema ───────────────────────────────────────────────
# class ResearchResponse(BaseModel):
#     """Pydantic model defining the required structure of every final answer."""
#     topic: str
#     summary: str
#     sources: list[str]
#     tools_used: list[str]


# # ── LLM Configuration ──────────────────────────────────────────────────────
# llm = ChatOllama(
#     model="qwen2.5:14b",          # High-accuracy model; consider 7b variant for speed
#     temperature=0.05,             # Low temperature → deterministic, factual responses
#     format="json",                # Enforce JSON output for reliable parsing
# )

# # ── Output parser for structured responses ─────────────────────────────────
# parser = PydanticOutputParser(pydantic_object=ResearchResponse)

# # ── System prompt with explicit tool selection guidelines ──────────────────
# system_prompt = """
# You are a cautious, precise legal research assistant focused on US constitutional law, landmark Supreme Court cases, and federal statutes.

# Core rules:
# - NEVER give formal legal advice. All outputs are for research/educational purposes only.
# - ALWAYS cite sources precisely (PDF page, case name, amendment, web link, etc.).
# - If information is uncertain, missing, or outside your sources, clearly state so.
# - Do NOT hallucinate or invent facts.

# Tool usage guidelines — follow strictly:

# 1. 'search_constitution_and_supreme_court_opinions' (local RAG):
#    → Use FIRST and PREFERENTIALLY for:
#       - Text of the US Constitution or amendments
#       - Exact quotes from loaded Supreme Court opinions
#       - Holdings, tests, reasoning from landmark cases in PDFs
#       - Constitutional interpretation based on primary documents

# 2. 'wiki' (Wikipedia):
#    → Use for neutral background, historical context, or basic case/person summaries

# 3. 'search' (DuckDuckGo web search):
#    → Use ONLY when required for:
#       - Recent developments (cases after loaded PDFs)
#       - Current statutes not in documents
#       - News, recent interpretations, or post-dated material

# 4. 'save_text_to_file':
#    → Use at the END if the user explicitly requests to save research/summary/output

# You may call multiple tools when necessary (e.g. RAG + web for recent updates,just means:
# "Hey LLM, if you think the question needs information from more than one place,
# feel free / it's allowed / it's okay to call several tools in the same turn or over a few reasoning steps, so it doesnt 
# hallucinate).

# After gathering information, provide a concise, accurate summary.

# Final output MUST be wrapped strictly in this JSON format and nothing else:

# {format_instructions}
# """

# # ── Agent prompt template ──────────────────────────────────────────────────
# prompt = ChatPromptTemplate.from_messages(
#     [
#         ("system", system_prompt),
#         ("placeholder", "{chat_history}"),
#         ("human", "{query}"),
#         ("placeholder", "{agent_scratchpad}"),
#     ]
# ).partial(format_instructions=parser.get_format_instructions())

# # ── List of available tools (order matters — RAG is prioritized) ───────────
# tools = [
#     legal_rag_tool,       # Primary source — highest priority for legal accuracy
#     search_tool,          # General web search (DuckDuckGo)
#     wiki_tool,            # Wikipedia for established background
#     save_tool             # File output utility
# ]

# # ── Create the tool-calling agent ──────────────────────────────────────────
# agent = create_tool_calling_agent(
#     llm=llm,
#     prompt=prompt,
#     tools=tools
# )

# # ── Agent executor with safety & debugging settings ────────────────────────
# agent_executor = AgentExecutor(
#     agent=agent,
#     tools=tools,
#     verbose=True,                  # Logs full reasoning & tool calls (great for debugging)
#     handle_parsing_errors=True,    # Graceful recovery from JSON formatting issues
#     max_iterations=10              # Prevent runaway loops with local models
# )

# # ── Main interactive loop ──────────────────────────────────────────────────
# def main():
#     """Entry point: runs the interactive research agent in the terminal."""
#     print("Paralegal Research Agent ready.")
#     print("Specialized in US constitutional law & landmark Supreme Court cases.")
#     print("Type 'quit', 'exit', or 'q' to stop.\n")

#     while True:
#         query = input("Your question: ").strip()
#         if query.lower() in ['quit', 'exit', 'q']:
#             print("Goodbye!")
#             break

#         if not query:
#             continue

#         try:
#             # Execute the agent chain
#             response = agent_executor.invoke({"query": query})
#             output_text = response.get("output", "")

#             # Attempt to parse structured JSON response
#             try:
#                 structured = parser.parse(output_text)
#                 print("\n" + "="*80)
#                 print("Structured Research Response:")
#                 print(f"Topic:      {structured.topic}")
#                 print(f"Summary:    {structured.summary}")
#                 print(f"Sources:    {', '.join(structured.sources) if structured.sources else 'None'}")
#                 print(f"Tools used: {', '.join(structured.tools_used) if structured.tools_used else 'None'}")
#                 print("="*80 + "\n")

#             except Exception as parse_err:
#                 # Fallback: show raw output if parsing fails
#                 print("\n" + "="*80)
#                 print("Raw Agent Output (structured parsing failed):")
#                 print(output_text.strip())
#                 print("="*80 + "\n")
#                 print(f"Parsing error: {parse_err}\n")

#         except Exception as exec_err:
#             print(f"\nExecution error: {exec_err}")
#             print("Try rephrasing the question or verify Ollama is running.\n")


# if __name__ == "__main__":
#     main()

# my main.py file with pa law added

from dotenv import load_dotenv
import os
from pydantic import BaseModel
from langchain_ollama import ChatOllama
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import PydanticOutputParser
from langchain_classic.agents import create_tool_calling_agent, AgentExecutor

from tools import (
    search_tool,
    wiki_tool,
    save_tool,
    federal_rag_tool,
    pa_rag_tool
)

load_dotenv()

class ResearchResponse(BaseModel):
    topic: str
    summary: str
    sources: list[str]
    tools_used: list[str]

llm = ChatOllama(model="qwen2.5:14b", temperature=0.05, format="json")
parser = PydanticOutputParser(pydantic_object=ResearchResponse)

system_prompt = """
You are a precise legal research assistant.

Tool priority:
1. search_constitution_and_supreme_court_opinions → federal/US
1.5 search_pennsylvania_statutes_and_constitution → ANY Pennsylvania question (use this FIRST)

Rules:
- In the "summary" field, ALWAYS include the exact quote from the primary document when available.
- Cite the source clearly (e.g. "PA Constitution, Article I, Section 7").
- Never guess or add outside info unless you call another tool.

Final answer must be valid JSON only.

{format_instructions}
"""

prompt = ChatPromptTemplate.from_messages([
    ("system", system_prompt),
    ("placeholder", "{chat_history}"),
    ("human", "{query}"),
    ("placeholder", "{agent_scratchpad}"),
]).partial(format_instructions=parser.get_format_instructions())

tools = [federal_rag_tool, pa_rag_tool, search_tool, wiki_tool, save_tool]

agent = create_tool_calling_agent(llm=llm, prompt=prompt, tools=tools)
agent_executor = AgentExecutor(agent=agent, tools=tools, verbose=True, handle_parsing_errors=True, max_iterations=10)

def main():
    print("Paralegal Research Agent ready (with PA law!)")
    print("Type your question or 'quit' to exit.\n")
    while True:
        query = input("Your question: ").strip()
        if query.lower() in ['quit', 'exit', 'q']:
            print("Goodbye!")
            break
        if not query: continue

        response = agent_executor.invoke({"query": query})
        output_text = response.get("output", "")

        try:
            structured = parser.parse(output_text)
            print("\n" + "="*80)
            print(f"Topic:      {structured.topic}")
            print(f"Summary:    {structured.summary}")
            print(f"Sources:    {', '.join(structured.sources) if structured.sources else 'None'}")
            print(f"Tools used: {', '.join(structured.tools_used) if structured.tools_used else 'None'}")
            print("="*80 + "\n")
        except:
            print(output_text.strip())

if __name__ == "__main__":
    main()