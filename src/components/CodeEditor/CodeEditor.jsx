import React from 'react';
import './CodeEditor.css';

const CodeEditor = ({ code, onChange, highlightLine, errorMessage }) => {
  const lines = code.split('\n');

  const handleChange = (e) => {
    onChange(e.target.value);
  };

  const handlePaste = (e) => {
    // Let the browser handle paste naturally
    // Just prevent any overlay interference
    e.stopPropagation();
  };

  return (
    <div className="code-editor-container">
      <div className="editor-header">
        <span className="editor-title">Python Code Editor</span>
        <span className="editor-language">PYTHON</span>
      </div>
      
      <div className="editor-content">
        <div className="line-numbers">
          {lines.map((_, index) => (
            <div
              key={index}
              className={`line-number ${highlightLine === index + 1 ? 'error-line' : ''}`}
            >
              {index + 1}
            </div>
          ))}
        </div>
        
        <textarea
          className="code-textarea"
          value={code}
          onChange={handleChange}
          onPaste={handlePaste}
          spellCheck="false"
          autoComplete="off"
          autoCorrect="off"
          autoCapitalize="off"
          wrap="off"
          placeholder="# Write your Python code here..."
        />
      </div>
      
      {highlightLine && errorMessage && (
        <div className="error-message">
          <span className="error-icon">!</span>
          <div className="error-content">
            <strong>Line {highlightLine}:</strong> {errorMessage}
          </div>
        </div>
      )}
    </div>
  );
};

export default CodeEditor;
