import React, { useState, useRef, useEffect } from 'react';
import ReactMarkdown from 'react-markdown';
import { apiClient } from '../api/client';
import './ChatInterface.css';

function ChatInterface({ systemReady }) {
  const [messages, setMessages] = useState([]);
  const [input, setInput] = useState('');
  const [loading, setLoading] = useState(false);
  const [showSources, setShowSources] = useState({});
  const [agentMode, setAgentMode] = useState(false);
  const messagesEndRef = useRef(null);

  const scrollToBottom = () => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  };

  useEffect(() => {
    scrollToBottom();
  }, [messages]);

  const handleSubmit = async (e) => {
    e.preventDefault();
    if (!input.trim() || loading) return;

    const userMessage = {
      role: 'user',
      content: input,
      timestamp: new Date().toISOString(),
    };

    setMessages((prev) => [...prev, userMessage]);
    setInput('');
    setLoading(true);

    try {
      let response, assistantMessage;
      
      if (agentMode) {
        // Agent mode - multi-step reasoning
        response = await apiClient.agentQuery(input);
        
        assistantMessage = {
          role: 'assistant',
          content: response.data.answer,
          timestamp: new Date().toISOString(),
          responseTime: response.data.response_time,
          inputTokens: response.data.input_tokens,
          outputTokens: response.data.output_tokens,
          agentMode: true,
          reasoningSteps: response.data.reasoning_steps,
          toolsUsed: response.data.tools_used,
        };
      } else {
        // Regular RAG mode
        const chatHistory = messages.map(msg => ({
          role: msg.role,
          content: msg.content
        }));

        response = await apiClient.query(input, chatHistory, true);
        
        assistantMessage = {
          role: 'assistant',
          content: response.data.answer,
          sources: response.data.sources,
          timestamp: new Date().toISOString(),
          responseTime: response.data.response_time,
          inputTokens: response.data.input_tokens,
          outputTokens: response.data.output_tokens,
        };
      }

      setMessages((prev) => [...prev, assistantMessage]);
    } catch (error) {
      console.error('Query failed:', error);
      const errorMessage = {
        role: 'assistant',
        content: `Error: ${error.response?.data?.detail || error.message}`,
        error: true,
        timestamp: new Date().toISOString(),
      };
      setMessages((prev) => [...prev, errorMessage]);
    } finally {
      setLoading(false);
    }
  };

  const toggleSources = (index) => {
    setShowSources((prev) => ({
      ...prev,
      [index]: !prev[index],
    }));
  };

  const clearChat = () => {
    if (window.confirm('Clear chat history?')) {
      setMessages([]);
      setShowSources({});
    }
  };

  if (!systemReady) {
    return (
      <div className="chat-container">
        <div className="chat-empty">
          <h2>⚠️ No Documents Indexed</h2>
          <p>Please upload PDFs first to start chatting.</p>
        </div>
      </div>
    );
  }

  return (
    <div className="chat-container">
      <div className="chat-header">
        <div className="header-left">
          <h2>Chat with your documents</h2>
          <div className="mode-toggle">
            <label className="toggle-switch">
              <input
                type="checkbox"
                checked={agentMode}
                onChange={(e) => setAgentMode(e.target.checked)}
              />
              <span className="toggle-slider"></span>
            </label>
            <span className="mode-label">
              {agentMode ? '🤖 Agent Mode' : '💬 Simple RAG'}
            </span>
            <span className="mode-hint">
              {agentMode ? '(multi-step reasoning, uses tools)' : '(fast, direct answers)'}
            </span>
          </div>
        </div>
        {messages.length > 0 && (
          <button onClick={clearChat} className="clear-btn">
            🗑️ Clear
          </button>
        )}
      </div>

      <div className="chat-messages">
        {messages.length === 0 && (
          <div className="chat-welcome">
            <h3>👋 Welcome!</h3>
            <p>Ask me anything about your documents.</p>
            <div className="example-questions">
              <p><strong>Example questions:</strong></p>
              {agentMode ? (
                <ul>
                  <li>How many PDFs are available? Search for "budget" in them.</li>
                  <li>What's the total if Document A says 100 and Document B says 20% increase?</li>
                  <li>List all PDFs and tell me which ones mention "project timeline"</li>
                  <li>Get metadata for report.pdf and summarize its key findings</li>
                </ul>
              ) : (
                <ul>
                  <li>What is this document about?</li>
                  <li>Summarize the key points</li>
                  <li>What does it say about [topic]?</li>
                </ul>
              )}
            </div>
          </div>
        )}

        {messages.map((message, index) => (
          <div key={index} className={`message ${message.role}`}>
            <div className="message-content">
              <div className="message-text">
                {message.role === 'assistant' ? (
                  <ReactMarkdown
                    components={{
                      p: ({children}) => <p style={{margin: '0.5em 0'}}>{children}</p>,
                    }}
                  >
                    {message.content}
                  </ReactMarkdown>
                ) : (
                  message.content
                )}
              </div>
              
              {message.role === 'assistant' && (message.responseTime || message.inputTokens || message.outputTokens) && (
                <div className="message-metadata">
                  {message.responseTime && (
                    <span className="meta-item" title="Response time">
                      ⏱️ {message.responseTime}s
                    </span>
                  )}
                  {message.inputTokens && (
                    <span className="meta-item" title="Input tokens">
                      📥 {message.inputTokens} tokens
                    </span>
                  )}
                  {message.outputTokens && (
                    <span className="meta-item" title="Output tokens">
                      📤 {message.outputTokens} tokens
                    </span>
                  )}
                </div>
              )}
              
              {message.agentMode && message.reasoningSteps && message.reasoningSteps.length > 0 && (
                <div className="message-reasoning">
                  <button 
                    onClick={() => toggleSources(index + '_reasoning')}
                    className="reasoning-toggle"
                  >
                    🧠 Reasoning Steps ({message.reasoningSteps.length})
                    {showSources[index + '_reasoning'] ? ' ▼' : ' ▶'}
                  </button>
                  
                  {showSources[index + '_reasoning'] && (
                    <div className="reasoning-list">
                      {message.toolsUsed && message.toolsUsed.length > 0 && (
                        <div className="tools-used">
                          <strong>🛠️ Tools Used:</strong> {message.toolsUsed.join(', ')}
                        </div>
                      )}
                      {message.reasoningSteps.map((step, i) => (
                        <div key={i} className="reasoning-step">
                          <div className="step-header">
                            <span className="step-number">Step {i + 1}</span>
                            <span className="step-tool">🔧 {step.tool}</span>
                          </div>
                          <div className="step-input">
                            <strong>Input:</strong> {step.input}
                          </div>
                          <div className="step-output">
                            <strong>Output:</strong> {step.output}
                          </div>
                        </div>
                      ))}
                    </div>
                  )}
                </div>
              )}
              
              {message.sources && message.sources.length > 0 && (
                <div className="message-sources">
                  <button 
                    onClick={() => toggleSources(index)}
                    className="sources-toggle"
                  >
                    📚 {message.sources.length} source{message.sources.length > 1 ? 's' : ''}
                    {showSources[index] ? ' ▼' : ' ▶'}
                  </button>
                  
                  {showSources[index] && (
                    <div className="sources-list">
                      {message.sources.map((source, i) => (
                        <div key={i} className="source-item">
                          <div className="source-meta">
                            {source.source && <span>📄 {source.source}</span>}
                            {source.page && <span>Page {source.page}</span>}
                          </div>
                          <div className="source-content">{source.content}</div>
                        </div>
                      ))}
                    </div>
                  )}
                </div>
              )}
            </div>
            <div className="message-timestamp">
              {new Date(message.timestamp).toLocaleTimeString()}
            </div>
          </div>
        ))}

        {loading && (
          <div className="message assistant loading">
            <div className="typing-indicator">
              <span></span>
              <span></span>
              <span></span>
            </div>
          </div>
        )}

        <div ref={messagesEndRef} />
      </div>

      <form onSubmit={handleSubmit} className="chat-input-form">
        <input
          type="text"
          value={input}
          onChange={(e) => setInput(e.target.value)}
          placeholder="Ask a question..."
          className="chat-input"
          disabled={loading}
        />
        <button type="submit" disabled={loading || !input.trim()} className="send-btn">
          {loading ? '⏳' : '➤'}
        </button>
      </form>
    </div>
  );
}

export default ChatInterface;
