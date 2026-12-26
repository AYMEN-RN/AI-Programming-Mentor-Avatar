import React from 'react';
import './CodeEditor.css';

const CodeEditor = ({ code, onChange, highlightLine, errorMessage }) => {
  const lines = code.split('\n');

  const handleChange = (e) => {
    onChange(e.target.value);
  };

  return (
    <div className="code-editor-container">
      <div className="editor-header">
        <span className="editor-title">Éditeur de Code Python</span>
        <span className="editor-language">Python</span>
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
          spellCheck="false"
          wrap="off"
        />
        
        <div className="code-overlay">
          {lines.map((line, index) => (
            <div
              key={index}
              className={`code-line ${highlightLine === index + 1 ? 'highlighted-error' : ''}`}
            >
              {line || '\n'}
            </div>
          ))}
        </div>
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
