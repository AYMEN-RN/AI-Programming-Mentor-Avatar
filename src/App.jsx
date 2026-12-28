import React, { useState, useEffect, useRef, useCallback } from 'react';
import Avatar3D from './components/Avatar3D/Avatar3D';
import CodeEditor from './components/CodeEditor/CodeEditor';
import TestResults from './components/TestResults/TestResults';
import VoiceControl from './components/VoiceSystem/VoiceControl';
import { analyzeCode, getMentorHelp, runTests, checkHealth, handleApiError } from './services/api';
import './App.css';

function App() {
  const [codeContent, setCodeContent] = useState(`# Write your Python code here
# Example:
# def hello():
#     print("Hello, World!")
`);

  const [testCode, setTestCode] = useState(`from student_code import calculate_sum

def test_calculate_sum():
    assert calculate_sum([1, 2, 3, 4, 5]) == 15`);

  const [question, setQuestion] = useState('');
  const [errorLine, setErrorLine] = useState(null);
  const [avatarEmotion, setAvatarEmotion] = useState('neutral');
  const [avatarSpeaking, setAvatarSpeaking] = useState(false);
  const [testResults, setTestResults] = useState(null);
  const [errorMessage, setErrorMessage] = useState('');
  const [isAnalyzing, setIsAnalyzing] = useState(false);
  const [isRunningTests, setIsRunningTests] = useState(false);
  const [detectionResult, setDetectionResult] = useState(null);
  const [mentorResponse, setMentorResponse] = useState(null);
  const [systemStatus, setSystemStatus] = useState(null);
  const [showTestEditor, setShowTestEditor] = useState(false);
  const speechRun = useRef(0);
  const speechTimer = useRef(null);

  const cancelSpeech = useCallback(() => {
    speechRun.current += 1;
    clearTimeout(speechTimer.current);
    speechTimer.current = null;
    window.speechSynthesis?.cancel();
  }, []);

  const stopSpeaking = () => {
    cancelSpeech();
    setAvatarSpeaking(false);
    setAvatarEmotion('neutral');
  };

  useEffect(() => () => cancelSpeech(), [cancelSpeech]);

  // Load voices and check backend health on mount
  useEffect(() => {
    checkHealth()
      .then((status) => setSystemStatus(status))
      .catch(() => setSystemStatus({ status: 'unreachable' }));

    const loadVoices = () => {
      if (window.speechSynthesis) {
        window.speechSynthesis.getVoices();
      }
    };

    loadVoices();

    if (window.speechSynthesis && window.speechSynthesis.onvoiceschanged !== undefined) {
      window.speechSynthesis.onvoiceschanged = loadVoices;
    }
  }, []);

  const handleAnalyzeCode = async () => {
    if (!codeContent.trim()) {
      setErrorMessage('Please enter some code to analyze');
      return;
    }

    setIsAnalyzing(true);
    setAvatarEmotion('thinking');
    setErrorMessage('');
    setErrorLine(null);
    setDetectionResult(null);
    setMentorResponse(null);

    try {
      // Step 1: Analyze code with ML detector + AST static analysis
      const detection = await analyzeCode(codeContent, true, 3);
      setDetectionResult(detection);

      // Check for syntax errors first
      if (detection.static_analysis && !detection.static_analysis.valid_syntax) {
        const diagnostic = detection.static_analysis.diagnostics[0];
        setErrorLine(diagnostic.line);
        setErrorMessage(`${diagnostic.kind}: ${diagnostic.message}`);
        setAvatarEmotion('concerned');

        try {
          const mentorData = await getMentorHelp(codeContent, question || null, true, 3, 5);
          setMentorResponse(mentorData);
          setAvatarEmotion('explaining');
          speakExplanation(mentorData.analysis.answer);
        } catch {
          speakExplanation(
            `I found a ${diagnostic.kind} on line ${diagnostic.line}. ${diagnostic.message}`
          );
        }
        return;
      }

      if (detection.model_available === false) {
        setErrorMessage('ML defect model is unavailable; only syntax check ran.');
        setAvatarEmotion('concerned');
        return;
      }

      // Step 2: Get mentor explanation with RAG when defect detected or user asked a question
      if (detection.has_defect || question.trim()) {
        setAvatarEmotion('thinking');
        const mentorData = await getMentorHelp(
          codeContent,
          question.trim() || null,
          true,
          3,
          5
        );
        setMentorResponse(mentorData);

        const suspectedLines = mentorData.detection?.suspected_lines || detection.suspected_lines || [];
        if (suspectedLines.length > 0) {
          setErrorLine(suspectedLines[0]);
        }
        if (detection.has_defect) {
          setErrorMessage(
            `Detected ${detection.predicted_label} (${Math.round((detection.confidence || 0) * 100)}% confidence)`
          );
        }

        setAvatarEmotion('explaining');
        speakExplanation(mentorData.analysis.answer);
      } else {
        setAvatarEmotion('happy');
        setErrorLine(null);
        const message = 'Great job! Your code looks clean. No defects detected.';
        setErrorMessage(message);
        speakExplanation(message);
      }
    } catch (error) {
      console.error('❌ Analysis failed:', error);
      const errorMsg = handleApiError(error);
      setErrorMessage(errorMsg);
      setAvatarEmotion('concerned');
      speakExplanation(`Sorry, I encountered an error: ${errorMsg}`);
    } finally {
      setIsAnalyzing(false);
    }
  };

  const handleRunTests = async () => {
    if (!codeContent.trim() || !testCode.trim()) {
      setErrorMessage('Please provide both Python code and pytest tests.');
      return;
    }

    setIsRunningTests(true);
    setErrorMessage('');
    try {
      const res = await runTests(codeContent, testCode, 5);
      const formatted = [
        {
          name: 'Pytest Execution',
          passed: Boolean(res.passed),
          message: (res.stdout || res.stderr || res.status || '').trim() || `Status: ${res.status}`,
        },
      ];
      setTestResults(formatted);
      setAvatarEmotion(res.passed ? 'happy' : 'concerned');
    } catch (error) {
      const errorMsg = handleApiError(error);
      setErrorMessage(errorMsg);
      setTestResults([
        {
          name: 'Pytest Execution',
          passed: false,
          message: errorMsg,
        },
      ]);
      setAvatarEmotion('concerned');
    } finally {
      setIsRunningTests(false);
    }
  };

  const speakExplanation = (text) => {
    if (!window.speechSynthesis || !text) return;

    cancelSpeech();
    const run = speechRun.current;

    const maxLength = 200;
    const chunks = [];

    if (text.length > maxLength) {
      const sentences = text.match(/[^.!?]+[.!?]+/g) || [text];
      let currentChunk = '';

      for (const sentence of sentences) {
        if ((currentChunk + sentence).length > maxLength) {
          if (currentChunk) chunks.push(currentChunk.trim());
          currentChunk = sentence;
        } else {
          currentChunk += sentence;
        }
      }
      if (currentChunk) chunks.push(currentChunk.trim());
    } else {
      chunks.push(text);
    }

    setAvatarSpeaking(true);

    const speakChunk = (chunkIndex) => {
      if (run !== speechRun.current) return;
      if (chunkIndex >= chunks.length) {
        setAvatarSpeaking(false);
        setAvatarEmotion('happy');
        return;
      }

      const chunk = chunks[chunkIndex];
      const utterance = new SpeechSynthesisUtterance(chunk);

      utterance.lang = 'en-US';
      utterance.rate = 1.0;
      utterance.pitch = 1.0;
      utterance.volume = 1.0;

      utterance.onend = () => {
        if (run === speechRun.current) {
          speechTimer.current = setTimeout(() => speakChunk(chunkIndex + 1), 100);
        }
      };

      utterance.onerror = (event) => {
        if (run !== speechRun.current) return;
        console.warn(`⚠️ Speech chunk ${chunkIndex + 1} error:`, event.error);
        setAvatarSpeaking(false);
        setAvatarEmotion('neutral');
      };

      const voices = window.speechSynthesis.getVoices();
      if (voices.length > 0) {
        let voice = voices.find(
          (v) => v.lang.startsWith('en') && v.localService === true && !v.name.includes('Online')
        );
        if (!voice) voice = voices.find((v) => v.lang.startsWith('en'));
        if (!voice) voice = voices.find((v) => v.localService === true);
        if (!voice) voice = voices[0];
        if (voice) utterance.voice = voice;
      }

      window.speechSynthesis.speak(utterance);
    };

    speechTimer.current = setTimeout(() => {
      speakChunk(0);
    }, 100);
  };

  const handleFixCode = async () => {
    // Generic smart fix based on detection results
    if (!detectionResult || !detectionResult.has_defect) {
      setErrorMessage('No defect detected to fix.');
      return;
    }

    let fixedCode = codeContent;
    let fixApplied = false;

    // Common Python fixes based on detected error type
    switch (detectionResult.predicted_label) {
      case 'syntax_error':
        // Try common syntax fixes
        fixedCode = fixedCode.replace(/total \+ num([^=]|$)/g, 'total += num$1');
        fixedCode = fixedCode.replace(/count \+ 1([^=]|$)/g, 'count += 1$1');
        fixApplied = fixedCode !== codeContent;
        break;
      
      case 'name_error':
        // Suggest adding missing variable (user needs to do this manually)
        setErrorMessage('NameError detected: Please define missing variables.');
        setAvatarEmotion('explaining');
        speakExplanation('Please define the missing variables in your code.');
        return;
      
      case 'type_error':
        // Common type fixes
        fixedCode = fixedCode.replace(/input\(\)/g, 'int(input())');
        fixApplied = fixedCode !== codeContent;
        break;
      
      case 'index_key_error':
        setErrorMessage('Index/Key error detected: Please check your array indices or dictionary keys.');
        return;
      
      default:
        setErrorMessage('No automatic fix available for this error type.');
        return;
    }

    if (fixApplied) {
      setCodeContent(fixedCode);
      setErrorLine(null);
      setErrorMessage('');
      setDetectionResult(null);
      setAvatarEmotion('happy');
      speakExplanation('I\'ve applied a fix. Please review the changes and analyze again.');
    } else {
      setErrorMessage('No automatic fix pattern matched. Please fix manually.');
    }
  };

  return (
    <div className="app-container">
      <div className="avatar-section">
        <Avatar3D
          emotion={avatarEmotion}
          isSpeaking={avatarSpeaking}
          pointingLine={errorLine}
        />
        <VoiceControl
          onSpeak={speakExplanation}
          onStop={stopSpeaking}
          isSpeaking={avatarSpeaking}
        />
      </div>

      <div className="workspace-section">
        <div className="header">
          <h1>AI Programming Mentor</h1>
          {systemStatus && (
            <div className="status-pills">
              <span className={`pill ${systemStatus.status === 'ok' ? 'ok' : 'warn'}`}>
                API: {systemStatus.status === 'ok' ? 'Connected' : 'Offline'}
              </span>
              <span className={`pill ${systemStatus.detector_available ? 'ok' : 'warn'}`}>
                Detector: {systemStatus.detector_model || (systemStatus.detector_available ? 'Ready' : 'AST Only')}
              </span>
              <span className={`pill ${systemStatus.rag_data_ready ? 'ok' : 'warn'}`}>
                RAG: {systemStatus.rag_data_ready ? 'Ready' : 'Not Indexed'}
              </span>
            </div>
          )}
        </div>

        <CodeEditor
          code={codeContent}
          onChange={setCodeContent}
          highlightLine={errorLine}
          errorMessage={errorMessage}
        />

        <div className="question-bar">
          <input
            type="text"
            className="question-input"
            placeholder="Optional question for the AI mentor (e.g., Why does this fail?)..."
            value={question}
            onChange={(e) => setQuestion(e.target.value)}
          />
        </div>

        <div className="controls">
          <button
            className="btn-primary"
            onClick={handleAnalyzeCode}
            disabled={isAnalyzing}
          >
            <span className="btn-icon">{isAnalyzing ? '⏳' : '⚡'}</span>
            {isAnalyzing ? 'Analyzing...' : 'Analyze Code'}
          </button>
          <button
            className="btn-secondary"
            onClick={() => setShowTestEditor((v) => !v)}
          >
            {showTestEditor ? 'Hide Tests' : 'Pytest Runner'}
          </button>
          <button
            className="btn-success"
            onClick={handleFixCode}
            disabled={!errorLine || isAnalyzing}
          >
            <span className="btn-icon">✓</span>
            Apply Fix
          </button>
          <button
            className="btn-test"
            onClick={() => speakExplanation('Hello! Voice test. If you hear this, the voice system is working.')}
            disabled={isAnalyzing}
          >
            <span className="btn-icon">♪</span>
            Test Voice
          </button>
        </div>

        {showTestEditor && (
          <div className="test-editor-card">
            <div className="test-editor-header">
              <span>Unit Tests (pytest)</span>
              <button
                className="btn-run-tests"
                onClick={handleRunTests}
                disabled={isRunningTests}
              >
                {isRunningTests ? 'Running...' : '▶ Run Tests'}
              </button>
            </div>
            <textarea
              className="test-textarea"
              value={testCode}
              onChange={(e) => setTestCode(e.target.value)}
              rows={5}
              spellCheck="false"
            />
          </div>
        )}

        {errorMessage && !errorLine && (
          <div className="status-banner">{errorMessage}</div>
        )}

        {detectionResult && (
          <div className="detection-summary">
            <span>
              <strong>Detection:</strong> {detectionResult.predicted_label || 'checked'}
            </span>
            {typeof detectionResult.confidence === 'number' && (
              <span>
                <strong>Confidence:</strong> {Math.round(detectionResult.confidence * 100)}%
              </span>
            )}
            {detectionResult.suspected_lines?.length > 0 && (
              <span>
                <strong>Suspected Lines:</strong> {detectionResult.suspected_lines.join(', ')}
              </span>
            )}
            {detectionResult.model_name && (
              <span>
                <strong>Model:</strong> {detectionResult.model_name}
              </span>
            )}
          </div>
        )}

        {/* Display mentor response with sources */}
        {mentorResponse && (
          <div className="mentor-response">
            <h3>📚 Analysis & Explanation</h3>
            <div className="mentor-answer">
              {mentorResponse.analysis.answer}
            </div>
            {mentorResponse.sources && mentorResponse.sources.length > 0 && (
              <div className="sources">
                <h4>📖 Sources:</h4>
                <ul>
                  {mentorResponse.sources.map((source, idx) => (
                    <li key={idx}>
                      <strong>{source.id}</strong>: {source.title}
                      {source.url && (
                        <a href={source.url} target="_blank" rel="noopener noreferrer">
                          🔗 Link
                        </a>
                      )}
                    </li>
                  ))}
                </ul>
              </div>
            )}
          </div>
        )}

        {testResults && (
          <TestResults results={testResults} />
        )}
      </div>
    </div>
  );
}

export default App;
