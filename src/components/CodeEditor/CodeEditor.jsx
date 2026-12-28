import React, { useMemo, useRef, useState } from 'react';
import './CodeEditor.css';

const LINE_HEIGHT = 24;

const CodeEditor = ({
  code,
  onChange,
  suspectedLines = [],
  errorMessage = '',
  samples = [],
  activeSampleId = null,
  onSelectSample,
  t,
}) => {
  const [scrollTop, setScrollTop] = useState(0);
  const textareaRef = useRef(null);

  const lines = useMemo(() => (code.length ? code.split('\n') : ['']), [code]);
  const suspectedSet = useMemo(
    () => new Set((suspectedLines || []).filter((line) => Number.isInteger(line) && line > 0)),
    [suspectedLines]
  );

  const handleKeyDown = (event) => {
    if (event.key !== 'Tab') return;
    event.preventDefault();
    const textarea = textareaRef.current;
    if (!textarea) return;
    const start = textarea.selectionStart;
    const end = textarea.selectionEnd;
    const indent = '    ';
    const nextCode = `${code.slice(0, start)}${indent}${code.slice(end)}`;
    onChange(nextCode);
    requestAnimationFrame(() => {
      textarea.selectionStart = start + indent.length;
      textarea.selectionEnd = start + indent.length;
    });
  };

  const handleScroll = (event) => {
    setScrollTop(event.currentTarget.scrollTop);
  };

  const lineCount = lines.length;

  return (
    <div className={`code-editor-container ${suspectedSet.size ? 'has-suspected' : ''}`}>
      <div className="editor-header">
        <div className="editor-title-group">
          <span className="editor-title">{t.editorTitle}</span>
          <span className="editor-meta">
            {lineCount} {t.linesLabel}
          </span>
        </div>
        <span className="editor-language">PYTHON</span>
      </div>

      {samples.length > 0 && (
        <div className="editor-samples" role="group" aria-label={t.samples}>
          <span className="samples-label">{t.samples} :</span>
          <div className="samples-list">
            {samples.map((sample) => (
              <button
                key={sample.id}
                type="button"
                className={`sample-chip ${activeSampleId === sample.id ? 'active' : ''}`}
                onClick={() => onSelectSample?.(sample.id)}
              >
                {sample.label}
              </button>
            ))}
          </div>
        </div>
      )}

      <div className="editor-body">
        <div className="line-numbers" aria-hidden="true">
          <div
            className="line-numbers-inner"
            style={{ transform: `translateY(-${scrollTop}px)` }}
          >
            {lines.map((_, index) => {
              const lineNumber = index + 1;
              const isSuspected = suspectedSet.has(lineNumber);
              return (
                <div
                  key={lineNumber}
                  className={`line-number-row ${isSuspected ? 'suspected' : ''}`}
                  style={{ height: LINE_HEIGHT }}
                >
                  <span className="line-num">{lineNumber}</span>
                  {isSuspected && <span className="line-marker" />}
                </div>
              );
            })}
          </div>
        </div>

        <div className="code-area">
          <div className="code-highlight-layer" aria-hidden="true">
            <div
              className="code-highlight-inner"
              style={{ transform: `translateY(-${scrollTop}px)` }}
            >
              {lines.map((_, index) => {
                const lineNumber = index + 1;
                const isSuspected = suspectedSet.has(lineNumber);
                return (
                  <div
                    key={lineNumber}
                    className={`code-line-row ${isSuspected ? 'suspected' : ''}`}
                    style={{ height: LINE_HEIGHT }}
                  >
                    {isSuspected && (
                      <span className="suspected-line-badge">⚠ {t.suspectedLine}</span>
                    )}
                  </div>
                );
              })}
            </div>
          </div>

          <textarea
            ref={textareaRef}
            className="code-textarea"
            value={code}
            onChange={(event) => onChange(event.target.value)}
            onKeyDown={handleKeyDown}
            onScroll={handleScroll}
            spellCheck="false"
            autoComplete="off"
            autoCorrect="off"
            autoCapitalize="off"
            wrap="off"
            placeholder="# Write your Python code here..."
            aria-label={t.editorTitle}
          />
        </div>
      </div>

      <div className="editor-footer">
        {errorMessage ? (
          <div className="editor-error" role="alert">
            <span className="editor-error-icon">!</span>
            <span>{errorMessage}</span>
          </div>
        ) : (
          <div className="editor-hint">{t.editorHint}</div>
        )}
      </div>
    </div>
  );
};

export default CodeEditor;
