# Agent Mode Documentation

## Overview
The agent mode provides advanced multi-step reasoning capabilities for complex queries that require using multiple tools and breaking down problems into steps.

## How It Works

### Agent Architecture
The agent uses LangChain's **ReAct** (Reasoning + Acting) pattern:
1. **Think**: Analyze what needs to be done
2. **Act**: Choose and use appropriate tools
3. **Observe**: Process tool results
4. **Repeat**: Continue until the answer is complete
5. **Conclude**: Provide final answer

### Available Tools

#### 1. **search_documents**
- **Purpose**: Search PDF content for information
- **Input**: Search query string
- **Output**: Relevant text excerpts with source and page numbers
- **Example**: "Find budget information in the documents"

#### 2. **list_pdfs**
- **Purpose**: List all available PDF documents
- **Input**: Any string (ignored)
- **Output**: List of PDF filenames with sizes
- **Example**: "Show me all available documents"

#### 3. **calculator**
- **Purpose**: Perform mathematical calculations
- **Input**: Mathematical expression (e.g., "25 * 4 + 10")
- **Output**: Calculated result
- **Example**: "What is 100 + 20% increase?"

#### 4. **get_pdf_metadata**
- **Purpose**: Get metadata for a specific PDF
- **Input**: PDF filename
- **Output**: File size, modification date, page count
- **Example**: "Get info about report.pdf"

## When to Use Agent Mode

### ✅ Best for:
- **Multi-step queries**: "How many PDFs mention X? List them and search for Y in each."
- **Calculations**: "If Document A says 100 and Document B says 20% increase, what's the total?"
- **Comparative analysis**: "Compare pricing across all budget documents"
- **Document discovery**: "List all PDFs and tell me which ones contain 'project timeline'"
- **Metadata queries**: "Show me the largest PDF and summarize its content"

### ❌ Not ideal for:
- Simple factual questions (use regular RAG - it's faster)
- Single document queries
- Straightforward summaries
- Time-sensitive queries (agent is slower)

## Example Queries

### Multi-Step Research
```
Question: "How many PDFs are available? Search for 'quarterly report' in them and tell me which ones have it."

Agent Steps:
1. list_pdfs → Gets all available PDFs
2. search_documents("quarterly report") → Searches content
3. Synthesizes → Lists PDFs containing the term
```

### Calculations
```
Question: "What's the total if budget.pdf says 50000 and expenses.pdf says 30000?"

Agent Steps:
1. search_documents("budget.pdf amount") → Finds 50000
2. search_documents("expenses.pdf amount") → Finds 30000
3. calculator("50000 + 30000") → Calculates 80000
4. Final Answer: The total is 80,000
```

### Document Analysis
```
Question: "Get metadata for annual_report.pdf and summarize its key findings"

Agent Steps:
1. get_pdf_metadata("annual_report.pdf") → Gets file info
2. search_documents("key findings annual report") → Retrieves content
3. Synthesizes → Provides metadata + summary
```

## Response Format

Agent responses include:

### Answer
The final answer to your question

### Reasoning Steps
Detailed trace showing:
- Each step taken
- Which tool was used
- Tool input
- Tool output

### Tools Used
Summary of all tools invoked during the query

### Metrics
- Response time
- Token usage (input/output)

## API Usage

### Endpoint
```http
POST /agent/query
Content-Type: application/json

{
  "question": "Your complex question here"
}
```

### Response
```json
{
  "answer": "Final answer...",
  "reasoning_steps": [
    {
      "tool": "list_pdfs",
      "input": "",
      "output": "Found 3 PDFs: report.pdf, budget.pdf..."
    }
  ],
  "tools_used": ["list_pdfs", "search_documents"],
  "response_time": 12.5,
  "input_tokens": 450,
  "output_tokens": 280
}
```

## Performance Considerations

### Speed
- **Agent Mode**: 5-30 seconds (depends on complexity)
- **Regular RAG**: 1-5 seconds

### Token Usage
- **Agent Mode**: 2-10x more tokens (multiple LLM calls)
- **Regular RAG**: More efficient for simple queries

### Best Practices
1. Use agent mode only when needed
2. Be specific in your questions
3. Agent may take multiple steps - be patient
4. Review reasoning steps to understand the process
5. If simple query, use regular RAG mode

## Limitations

### Current Constraints
- Maximum 10 iterations per query
- 60 second timeout
- Calculator only supports basic math operations
- Cannot access external resources (only your uploaded PDFs)

### Future Enhancements
- Web search integration
- Table extraction tool
- Chart/graph analysis
- Multi-PDF comparison tool
- Custom tool creation

## Troubleshooting

### Agent gives incomplete answers
- The query may be too complex
- Try breaking it into simpler questions
- Check if required PDFs are uploaded

### Agent uses wrong tools
- Be more specific in your question
- Mention which documents to search
- Specify what kind of operation you need

### Timeout errors
- Query is too complex
- Try simplifying the question
- Use regular RAG for straightforward queries

## Examples by Use Case

### Document Discovery
```
"List all PDFs and tell me which ones are larger than 5MB"
→ Uses: list_pdfs, get_pdf_metadata, calculator
```

### Cross-Document Analysis
```
"Search for 'revenue' in all quarterly reports and calculate the total"
→ Uses: list_pdfs, search_documents, calculator
```

### Metadata + Content
```
"Show me info about the newest PDF and summarize its main topics"
→ Uses: list_pdfs, get_pdf_metadata, search_documents
```

### Complex Reasoning
```
"If report A mentions a 15% increase and report B shows 20% decrease, what's the net change?"
→ Uses: search_documents (2x), calculator
```
