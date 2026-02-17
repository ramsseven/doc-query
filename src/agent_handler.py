"""Agent-based query handler with tools for complex multi-step queries."""
from typing import List, Dict, Any, Union, Tuple
from pathlib import Path
import re

from langchain.agents import AgentExecutor, create_react_agent, AgentOutputParser
from langchain.tools import Tool
from langchain_core.prompts import PromptTemplate
from langchain_core.vectorstores import VectorStoreRetriever
from langchain_core.agents import AgentAction, AgentFinish

from src.config import config
from src.utils import setup_logger

logger = setup_logger("agent_handler")


# ============================================================
# CUSTOM OUTPUT PARSER
# ============================================================

class CustomReActParser(AgentOutputParser):
    """Custom parser that handles the local LLM's output format more leniently."""
    
    def parse(self, text: str) -> Union[AgentAction, AgentFinish]:
        """Parse the LLM output into an agent action or finish."""
        # Clean markdown and formatting
        cleaned_text = text.replace("`", "").replace("()", "").replace("**", "").replace("*", "")
        
        # Check for final answer
        if "Final Answer:" in cleaned_text or "final answer:" in cleaned_text.lower():
            final_answer_text = re.split(r"final answer:", cleaned_text, flags=re.IGNORECASE)[-1].strip()
            return AgentFinish(
                return_values={"output": final_answer_text},
                log=text,
            )
        
        # Look for Action: pattern (case insensitive, handles markdown)
        action_match = re.search(r"Action:\s*(\w+)", cleaned_text, re.IGNORECASE)
        if not action_match:
            # If no action found, check if this is initial thought without action yet
            # In this case, we should return a "continue thinking" action
            raise ValueError(f"Could not parse action from: {text[:100]}")
        
        action = action_match.group(1).strip()
        
        # Look for Action Input: pattern (optional, default to empty string)
        input_match = re.search(r"Action Input:\s*(.+?)(?=\n|Observation:|$)", cleaned_text, re.IGNORECASE | re.DOTALL)
        action_input = input_match.group(1).strip() if input_match else ""
        
        return AgentAction(tool=action, tool_input=action_input, log=text)
    
    def get_format_instructions(self) -> str:
        """Return format instructions for the LLM."""
        return ""


# ============================================================
# CUSTOM ERROR HANDLER
# ============================================================

def custom_parsing_error_handler(error: Exception) -> str:
    """
    Custom handler for agent parsing errors.
    Attempts to extract useful information from malformed output.
    """
    error_str = str(error)
    # Use ASCII-safe logging to avoid Windows encoding issues
    safe_error = error_str.encode('ascii', errors='replace').decode('ascii')
    logger.warning(f"Agent parsing error: {safe_error[:200]}")
    
    # If the error contains action information, try to guide the agent
    if "Action" in error_str or "action" in error_str:
        return """Your previous output had formatting issues. Remember:

1. Action must be EXACTLY one of: search_documents, list_pdfs, calculator, get_pdf_metadata
2. Do NOT use parentheses like list_pdfs()
3. Do NOT use backticks or markdown like `list_pdfs`
4. Do NOT use asterisks or other formatting

Correct format:
Action: list_pdfs
Action Input: 

Now try again with the correct format."""
    
    return "There was a formatting error. Please follow the exact format shown in the instructions."


# ============================================================
# AGENT PROMPT
# ============================================================

AGENT_PROMPT = PromptTemplate.from_template("""Answer this question using the available tools.

Tools: {tool_names}

{tools}

Format (use exactly):
Thought: [think]
Action: [tool name]
Action Input: [input]
Observation: [wait for result]
Thought: [decide next]
Final Answer: [answer]

Question: {input}
{agent_scratchpad}""")


# ============================================================
# TOOL FUNCTIONS
# ============================================================

def create_search_documents_tool(retriever: VectorStoreRetriever) -> Tool:
    """Tool for searching PDF documents."""
    
    def search_func(query: str) -> str:
        """Search PDF documents for relevant information."""
        try:
            docs = retriever.get_relevant_documents(query, k=3)
            if not docs:
                return "No relevant documents found."
            
            results = []
            for i, doc in enumerate(docs, 1):
                page = doc.metadata.get('page', 'N/A')
                source = doc.metadata.get('source', 'Unknown')
                content = doc.page_content[:300]
                results.append(f"Result {i} (Source: {source}, Page: {page}):\n{content}")
            
            return "\n\n".join(results)
        except Exception as e:
            logger.error(f"Search error: {e}")
            return f"Error searching documents: {str(e)}"
    
    return Tool(
        name="search_documents",
        func=search_func,
        description="Search PDF documents for information. Input should be a search query string. Returns relevant text excerpts with source and page information."
    )


def create_list_pdfs_tool() -> Tool:
    """Tool for listing available PDFs."""
    
    def list_func(query: str = "") -> str:
        """List all available PDF documents."""
        try:
            pdfs_dir = Path(config.get("data.pdfs_dir", "data/pdfs"))
            if not pdfs_dir.exists():
                return "No PDFs directory found."
            
            pdfs = list(pdfs_dir.glob("*.pdf"))
            if not pdfs:
                return "No PDF files found."
            
            result = f"Found {len(pdfs)} PDF(s):\n"
            for pdf in sorted(pdfs):
                size_mb = pdf.stat().st_size / (1024 * 1024)
                result += f"- {pdf.name} ({size_mb:.2f} MB)\n"
            
            return result
        except Exception as e:
            logger.error(f"List PDFs error: {e}")
            return f"Error listing PDFs: {str(e)}"
    
    return Tool(
        name="list_pdfs",
        func=list_func,
        description="List all available PDF documents. Input can be empty or any string. Returns list of PDF filenames with sizes."
    )


def create_calculator_tool() -> Tool:
    """Tool for mathematical calculations."""
    
    def calc_func(expression: str) -> str:
        """Evaluate mathematical expressions safely."""
        try:
            # Safe evaluation - only allow numbers and basic operators
            allowed_chars = set("0123456789+-*/.()\s")
            if not all(c in allowed_chars for c in expression):
                return "Error: Expression contains invalid characters. Only use numbers and +, -, *, /, (, )"
            
            # Evaluate
            result = eval(expression, {"__builtins__": {}}, {})
            return f"Result: {result}"
        except Exception as e:
            logger.error(f"Calculator error: {e}")
            return f"Error calculating: {str(e)}"
    
    return Tool(
        name="calculator",
        func=calc_func,
        description="Perform mathematical calculations. Input should be a mathematical expression like '25 * 4 + 10' or '(100 + 50) / 2'. Returns the calculated result."
    )


def create_get_metadata_tool() -> Tool:
    """Tool for getting PDF metadata."""
    
    def metadata_func(filename: str) -> str:
        """Get metadata for a specific PDF."""
        try:
            pdfs_dir = Path(config.get("data.pdfs_dir", "data/pdfs"))
            pdf_path = pdfs_dir / filename.strip()
            
            if not pdf_path.exists():
                return f"PDF '{filename}' not found."
            
            from datetime import datetime
            stats = pdf_path.stat()
            size_mb = stats.st_size / (1024 * 1024)
            modified = datetime.fromtimestamp(stats.st_mtime).strftime('%Y-%m-%d %H:%M:%S')
            
            # Try to get page count
            try:
                import fitz  # PyMuPDF
                doc = fitz.open(pdf_path)
                pages = len(doc)
                doc.close()
                page_info = f"Pages: {pages}\n"
            except:
                page_info = ""
            
            return f"""Metadata for '{filename}':
{page_info}Size: {size_mb:.2f} MB
Modified: {modified}"""
        except Exception as e:
            logger.error(f"Metadata error: {e}")
            return f"Error getting metadata: {str(e)}"
    
    return Tool(
        name="get_pdf_metadata",
        func=metadata_func,
        description="Get metadata for a specific PDF file. Input should be the PDF filename (e.g., 'document.pdf'). Returns file size, modification date, and page count."
    )


# ============================================================
# AGENT HANDLER
# ============================================================

class AgentHandler:
    """
    Agent-based query handler using LangChain ReAct agent.
    
    Can use multiple tools to answer complex queries:
    - search_documents: Search PDF content
    - list_pdfs: List available documents
    - calculator: Perform calculations
    - get_pdf_metadata: Get file information
    """
    
    def __init__(self, llm, retriever: VectorStoreRetriever):
        """Initialize agent with LLM and retriever."""
        # Use a lower temperature LLM for more consistent formatting
        from langchain_openai import ChatOpenAI
        from src.config import config
        
        self.llm = ChatOpenAI(
            base_url=config.lm_studio_base_url,
            api_key=config.lm_studio_api_key,
            model=config.lm_studio_model,
            temperature=0,
            max_tokens=150,  # Even shorter - just enough for Action/Action Input
        )
        self.retriever = retriever
        
        # Create tools
        self.tools = [
            create_search_documents_tool(retriever),
            create_list_pdfs_tool(),
            create_calculator_tool(),
            create_get_metadata_tool(),
        ]
        
        # Create agent with standard approach
        self.agent = create_react_agent(
            llm=self.llm,
            tools=self.tools,
            prompt=AGENT_PROMPT
        )
        
        # Create executor with custom error handling
        self.agent_executor = AgentExecutor(
            agent=self.agent,
            tools=self.tools,
            verbose=False,
            max_iterations=8,  # Reduced to prevent excessive retries
            max_execution_time=30,
            early_stopping_method="force",
            handle_parsing_errors=self._handle_parsing_error,
            return_intermediate_steps=True
        )
        
        logger.info(f"AgentHandler initialized with {len(self.tools)} tools")
    
    def _handle_parsing_error(self, error: Exception) -> str:
        """Handle parsing errors by providing clear guidance to retry."""
        error_str = str(error)
        safe_error = error_str.encode('ascii', errors='replace').decode('ascii')
        logger.warning(f"Parsing error: {safe_error[:150]}")
        
        # Return minimal instructions
        return """Format error. Use ONLY:
Action: tool_name
Action Input: value"""
    
    def query(self, question: str) -> Dict[str, Any]:
        """
        Execute agent query.
        
        Args:
            question: User's question
            
        Returns:
            Dictionary with answer, reasoning steps, and tool usage
        """
        try:
            logger.info(f"Agent query: '{question[:60]}'")
            
            # Execute agent
            result = self.agent_executor.invoke({"input": question})
            
            # Extract reasoning steps
            steps = []
            for step in result.get("intermediate_steps", []):
                action, observation = step
                tool_name = action.tool if hasattr(action, 'tool') else str(action)
                tool_input = action.tool_input if hasattr(action, 'tool_input') else ""
                
                steps.append({
                    "tool": tool_name,
                    "input": str(tool_input),
                    "output": str(observation)[:500]  # Truncate long outputs
                })
                
                # Log each step
                logger.info(f"Agent used tool: {tool_name} with input: {str(tool_input)[:100]}")
            
            logger.info(f"Agent completed with {len(steps)} steps")
            
            # Get the output
            output = result.get("output", "")
            
            # If no output but we have steps, create a summary from the last observation
            if not output and steps:
                last_step = steps[-1]
                output = f"Based on the available information:\n\n{last_step['output']}\n\n(Note: Agent reached iteration limit. Try rephrasing your question more specifically.)"
                logger.warning("Agent reached iteration limit without final answer")
            elif not output:
                output = "I couldn't generate an answer. Please try rephrasing your question."
            
            return {
                "answer": output,
                "reasoning_steps": steps,
                "tools_used": list(set(s["tool"] for s in steps))
            }
            
        except Exception as e:
            logger.error(f"Agent query failed: {e}", exc_info=True)
            return {
                "answer": f"I encountered an error while processing your request: {str(e)}",
                "reasoning_steps": [],
                "tools_used": [],
                "error": str(e)
            }
