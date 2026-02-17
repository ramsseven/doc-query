import React, { useState, useEffect } from 'react';
import { apiClient } from '../api/client';
import './PDFUpload.css';

function PDFUpload({ onUploadSuccess }) {
  const [selectedFile, setSelectedFile] = useState(null);
  const [uploading, setUploading] = useState(false);
  const [uploadProgress, setUploadProgress] = useState(0);
  const [uploadResult, setUploadResult] = useState(null);
  const [pdfs, setPdfs] = useState([]);
  const [dragActive, setDragActive] = useState(false);
  const [deletingPdf, setDeletingPdf] = useState(null);

  useEffect(() => {
    fetchPDFs();
  }, []);

  const fetchPDFs = async () => {
    try {
      const response = await apiClient.listPDFs();
      setPdfs(response.data);
    } catch (error) {
      console.error('Failed to fetch PDFs:', error);
    }
  };

  const handleFileSelect = (e) => {
    const file = e.target.files[0];
    if (file && file.type === 'application/pdf') {
      setSelectedFile(file);
      setUploadResult(null);
    } else {
      alert('Please select a PDF file');
    }
  };

  const handleDrag = (e) => {
    e.preventDefault();
    e.stopPropagation();
    if (e.type === 'dragenter' || e.type === 'dragover') {
      setDragActive(true);
    } else if (e.type === 'dragleave') {
      setDragActive(false);
    }
  };

  const handleDrop = (e) => {
    e.preventDefault();
    e.stopPropagation();
    setDragActive(false);

    const file = e.dataTransfer.files[0];
    if (file && file.type === 'application/pdf') {
      setSelectedFile(file);
      setUploadResult(null);
    } else {
      alert('Please drop a PDF file');
    }
  };

  const handleUpload = async () => {
    if (!selectedFile) return;

    setUploading(true);
    setUploadProgress(0);
    setUploadResult(null);

    try {
      const response = await apiClient.uploadPDF(
        selectedFile,
        (progress) => setUploadProgress(progress)
      );

      setUploadResult({
        success: true,
        ...response.data,
      });

      setSelectedFile(null);
      fetchPDFs();
      
      if (onUploadSuccess) {
        onUploadSuccess();
      }
    } catch (error) {
      console.error('Upload failed:', error);
      setUploadResult({
        success: false,
        error: error.response?.data?.detail || error.message,
      });
    } finally {
      setUploading(false);
      setUploadProgress(0);
    }
  };

  const handleClearAll = async () => {
    if (!window.confirm('This will delete all PDFs and vector database. Continue?')) {
      return;
    }

    try {
      await apiClient.clearDatabase(true);
      setPdfs([]);
      setUploadResult({
        success: true,
        message: 'All data cleared successfully',
      });
      
      if (onUploadSuccess) {
        onUploadSuccess();
      }
    } catch (error) {
      console.error('Clear failed:', error);
      alert('Failed to clear data: ' + error.message);
    }
  };

  const handleDeletePdf = async (filename) => {
    if (!window.confirm(`Delete "${filename}"? This will remove it from the vector database.`)) {
      return;
    }

    setDeletingPdf(filename);
    try {
      await apiClient.deletePDF(filename);
      setUploadResult({
        success: true,
        message: `PDF "${filename}" deleted successfully`,
      });
      fetchPDFs();
      
      if (onUploadSuccess) {
        onUploadSuccess();
      }
    } catch (error) {
      console.error('Delete failed:', error);
      setUploadResult({
        success: false,
        error: error.response?.data?.detail || error.message,
      });
    } finally {
      setDeletingPdf(null);
    }
  };

  const formatFileSize = (bytes) => {
    if (bytes < 1024) return bytes + ' B';
    if (bytes < 1024 * 1024) return (bytes / 1024).toFixed(1) + ' KB';
    return (bytes / (1024 * 1024)).toFixed(1) + ' MB';
  };

  const formatDate = (timestamp) => {
    return new Date(timestamp * 1000).toLocaleString();
  };

  return (
    <div className="upload-container">
      <div className="upload-section">
        <h2>Upload PDF Documents</h2>

        <div
          className={`upload-dropzone ${dragActive ? 'active' : ''}`}
          onDragEnter={handleDrag}
          onDragLeave={handleDrag}
          onDragOver={handleDrag}
          onDrop={handleDrop}
        >
          <input
            type="file"
            accept=".pdf"
            onChange={handleFileSelect}
            id="file-input"
            className="file-input"
          />
          <label htmlFor="file-input" className="file-label">
            <div className="upload-icon">📄</div>
            <div className="upload-text">
              {selectedFile ? (
                <>
                  <strong>{selectedFile.name}</strong>
                  <span>{formatFileSize(selectedFile.size)}</span>
                </>
              ) : (
                <>
                  <strong>Click to browse</strong> or drag and drop
                  <span>PDF files only</span>
                </>
              )}
            </div>
          </label>
        </div>

        {selectedFile && (
          <button
            onClick={handleUpload}
            disabled={uploading}
            className="upload-btn"
          >
            {uploading ? `Uploading... ${uploadProgress}%` : 'Upload & Process'}
          </button>
        )}

        {uploading && (
          <div className="progress-bar">
            <div
              className="progress-fill"
              style={{ width: `${uploadProgress}%` }}
            ></div>
          </div>
        )}

        {uploadResult && (
          <div className={`upload-result ${uploadResult.success ? 'success' : 'error'}`}>
            {uploadResult.success ? (
              <>
                <div className="result-icon">✅</div>
                <div className="result-text">
                  <strong>{uploadResult.message}</strong>
                  {uploadResult.filename && (
                    <div className="result-details">
                      <span>📄 {uploadResult.filename}</span>
                      <span>📊 {uploadResult.chunks_created} chunks</span>
                      <span>📑 {uploadResult.pages_processed} pages</span>
                    </div>
                  )}
                </div>
              </>
            ) : (
              <>
                <div className="result-icon">❌</div>
                <div className="result-text">
                  <strong>Upload failed</strong>
                  <span>{uploadResult.error}</span>
                </div>
              </>
            )}
          </div>
        )}
      </div>

      <div className="pdfs-section">
        <div className="pdfs-header">
          <h3>Uploaded PDFs ({pdfs.length})</h3>
          {pdfs.length > 0 && (
            <button onClick={handleClearAll} className="clear-all-btn">
              🗑️ Clear All
            </button>
          )}
        </div>

        {pdfs.length === 0 ? (
          <div className="pdfs-empty">
            <p>No PDFs uploaded yet</p>
          </div>
        ) : (
          <div className="pdfs-list">
            {pdfs.map((pdf, index) => (
              <div key={index} className="pdf-item">
                <div className="pdf-icon">📄</div>
                <div className="pdf-info">
                  <div className="pdf-name">{pdf.filename}</div>
                  <div className="pdf-meta">
                    {formatFileSize(pdf.size)} • {formatDate(pdf.modified)}
                  </div>
                </div>
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  );
}

export default PDFUpload;
