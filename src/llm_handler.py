from langchain_openai import ChatOpenAI
from langchain_core.vectorstores import VectorStoreRetriever
from langchain.chains import RetrievalQA

# ConversationalRetrievalChain — moved between langchain versions
# try all known locations so any version works
try:
    from langchain.chains import ConversationalRetrievalChain          # >= 0.2.x
except ImportError:
    from langchain.chains.conversational_retrieval.base import ConversationalRetrievalChain  # 0.1.x

# ConversationBufferMemory
try:
    from langchain.memory import ConversationBufferMemory               # >= 0.1.x
except ImportError:
    from langchain_community.memory import ConversationBufferMemory     # fallback

# PromptTemplate
try:
    from langchain_core.prompts import PromptTemplate                   # >= 0.1.x
except ImportError:
    from langchain.prompts import PromptTemplate                        # older

# OpenAI callback for token tracking
try:
    from langchain_community.callbacks import get_openai_callback       # >= 0.2.x
except ImportError:
    try:
        from langchain.callbacks import get_openai_callback              # 0.1.x
    except ImportError:
        get_openai_callback = None  # Fallback if not available

from src.config import config
from src.utils import setup_logger

logger = setup_logger("llm_handler")


# ============================================================
# PROMPT TEMPLATES
# ============================================================

QA_PROMPT = PromptTemplate(
    input_variables=["context", "question"],
    template="""You are a helpful assistant answering questions about a document.
Answer using ONLY the context provided below.
If the answer is not in the context, say "I cannot find this information in the document."
Always reference the page number when citing specific information.

Context:
{context}

Question: {question}

Answer:"""
)

CONDENSE_QUESTION_PROMPT = PromptTemplate(
    input_variables=["chat_history", "question"],
    template="""Given the conversation history and a follow-up question,
rephrase the follow-up question to be a standalone question.

Chat History:
{chat_history}

Follow-up Question: {question}

Standalone Question:"""
)


# ============================================================
# LLM HANDLER
# ============================================================

class LLMHandler:
    """
    Manages the LM Studio LLM and LangChain QA chains.

    LangChain used:
      - ChatOpenAI                   : points to LM Studio localhost:1234
      - RetrievalQA                  : single-turn Q&A chain
      - ConversationalRetrievalChain : multi-turn chain with memory
      - ConversationBufferMemory     : stores chat history across turns
      - PromptTemplate               : structured prompts
    """

    def __init__(self,
                 base_url: str | None = None,
                 api_key: str | None = None,
                 model: str | None = None,
                 temperature: float | None = None,
                 max_tokens: int | None = None):

        self.base_url    = base_url    or config.lm_studio_base_url
        self.api_key     = api_key     or config.lm_studio_api_key
        self.model       = model       or config.lm_studio_model
        self.temperature = temperature or config.get("llm.temperature", 0.7)
        self.max_tokens  = max_tokens  or config.get("llm.max_tokens", 1000)

        # LangChain ChatOpenAI pointing at LM Studio local server
        self.llm = ChatOpenAI(
            base_url=self.base_url,
            api_key=self.api_key,
            model=self.model,
            temperature=self.temperature,
            max_tokens=self.max_tokens
        )

        logger.info(
            f"LLMHandler ready | "
            f"base_url={self.base_url} | "
            f"model={self.model}"
        )

    def build_qa_chain(self, retriever: VectorStoreRetriever) -> RetrievalQA:
        """
        Single-turn RetrievalQA chain.
        One .invoke() call: embed -> retrieve -> prompt -> LLM -> answer.
        """
        chain = RetrievalQA.from_chain_type(
            llm=self.llm,
            chain_type="stuff",
            retriever=retriever,
            chain_type_kwargs={"prompt": QA_PROMPT},
            return_source_documents=True
        )
        logger.info("RetrievalQA chain built (single-turn)")
        return chain

    def build_conversation_chain(
        self, retriever: VectorStoreRetriever
    ) -> ConversationalRetrievalChain:
        """
        Multi-turn ConversationalRetrievalChain with memory.
        Remembers previous questions automatically.
        """
        memory = ConversationBufferMemory(
            memory_key="chat_history",
            return_messages=True,
            output_key="answer"
        )

        chain = ConversationalRetrievalChain.from_llm(
            llm=self.llm,
            retriever=retriever,
            memory=memory,
            condense_question_prompt=CONDENSE_QUESTION_PROMPT,
            return_source_documents=True,
            verbose=False
        )
        logger.info("ConversationalRetrievalChain built (multi-turn)")
        return chain

    def ask(self, chain: RetrievalQA, question: str) -> dict:
        """Single-turn question using RetrievalQA chain"""
        logger.info(f"QA question: '{question[:60]}'")
        
        # Use callback to capture token usage if available
        token_usage = {"prompt_tokens": 0, "completion_tokens": 0, "total_tokens": 0}
        
        if get_openai_callback:
            with get_openai_callback() as cb:
                result = chain.invoke({"query": question})
                token_usage = {
                    "prompt_tokens": cb.prompt_tokens,
                    "completion_tokens": cb.completion_tokens,
                    "total_tokens": cb.total_tokens
                }
        else:
            result = chain.invoke({"query": question})
        
        sources = [
            {
                "page"  : doc.metadata.get("page", "N/A"),
                "source": doc.metadata.get("source", "Unknown"),
                "text"  : doc.page_content[:200] + "..."
            }
            for doc in result.get("source_documents", [])
        ]
        
        return {
            "answer": result["result"],
            "sources": sources,
            "token_usage": token_usage
        }

    def chat(self, chain: ConversationalRetrievalChain,
             question: str) -> dict:
        """Multi-turn question using ConversationalRetrievalChain"""
        logger.info(f"Chat question: '{question[:60]}'")
        
        # Use callback to capture token usage if available
        token_usage = {"prompt_tokens": 0, "completion_tokens": 0, "total_tokens": 0}
        
        if get_openai_callback:
            with get_openai_callback() as cb:
                result = chain.invoke({"question": question})
                token_usage = {
                    "prompt_tokens": cb.prompt_tokens,
                    "completion_tokens": cb.completion_tokens,
                    "total_tokens": cb.total_tokens
                }
        else:
            result = chain.invoke({"question": question})
        
        sources = [
            {
                "page"  : doc.metadata.get("page", "N/A"),
                "source": doc.metadata.get("source", "Unknown"),
                "text"  : doc.page_content[:200] + "..."
            }
            for doc in result.get("source_documents", [])
        ]
        
        return {
            "answer": result["answer"],
            "sources": sources,
            "token_usage": token_usage
        }