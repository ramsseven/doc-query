import React, { useState, useEffect } from 'react';
import ChatInterface from './components/ChatInterface';
import PDFUpload from './components/PDFUpload';
import StatusBar from './components/StatusBar';
import StatsPanel from './components/StatsPanel';
import { apiClient } from './api/client';
import './App.css';

function App() {
  const [status, setStatus] = useState(null);
  const [loading, setLoading] = useState(true);
  const [activeTab, setActiveTab] = useState('chat');

  const fetchStatus = async () => {
    try {
      const response = await apiClient.getStatus();
      setStatus(response.data);
    } catch (error) {
      console.error('Failed to fetch status:', error);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchStatus();
    const interval = setInterval(fetchStatus, 10000); // Refresh every 10s
    return () => clearInterval(interval);
  }, []);

  const handleUploadSuccess = () => {
    fetchStatus();
  };

  if (loading) {
    return (
      <div className="app loading">
        <div className="spinner"></div>
        <p>Loading...</p>
      </div>
    );
  }

  return (
    <div className="app">
      <header className="app-header">
        <h1>📄 PDF RAG System</h1>
        <p>AI-powered question-answering for PDF documents</p>
      </header>

      <StatusBar status={status} onRefresh={fetchStatus} />

      <div className="tabs">
        <button 
          className={activeTab === 'chat' ? 'active' : ''}
          onClick={() => setActiveTab('chat')}
        >
          💬 Chat
        </button>
        <button 
          className={activeTab === 'upload' ? 'active' : ''}
          onClick={() => setActiveTab('upload')}
        >
          📤 Upload PDFs
        </button>
      </div>

      <main className="app-main">
        <div className="main-content">
          {activeTab === 'chat' && (
            <ChatInterface systemReady={status?.vector_db_exists} />
          )}
          {activeTab === 'upload' && (
            <PDFUpload onUploadSuccess={handleUploadSuccess} />
          )}
        </div>
        
        {activeTab === 'chat' && (
          <aside className="stats-sidebar">
            <StatsPanel />
          </aside>
        )}
      </main>

      <footer className="app-footer">
        <p>Powered by LangChain + LM Studio + ChromaDB</p>
      </footer>
    </div>
  );
}

export default App;
