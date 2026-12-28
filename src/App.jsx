import React, { useCallback, useEffect, useMemo, useRef, useState } from 'react';
import Avatar3D from './components/Avatar3D/Avatar3D';
import CodeEditor from './components/CodeEditor/CodeEditor';
import TestResults from './components/TestResults/TestResults';
import VoiceControl from './components/VoiceSystem/VoiceControl';
import MarkdownView from './components/Markdown/MarkdownView';
import {
  analyzeCode,
  checkHealth,
  fixCode,
  generateTests,
  getMentorHelp,
  handleApiError,
  runTests,
} from './services/api';
import { SAMPLES, DEFAULT_SAMPLE_ID, getSampleById } from './data/samples';
import { useSpeech } from './hooks/useSpeech';
import { useSpeechRecognition } from './hooks/useSpeechRecognition';
import { STRINGS } from './i18n';
import './App.css';

const getInitialLanguage = () => {
  try {
    const saved = window.localStorage.getItem('mentor-language');
    if (saved === 'fr' || saved === 'en') return saved;
  } catch {
    // ignore storage failures
  }
  return (navigator.language || 'en').toLowerCase().startsWith('fr') ? 'fr' : 'en';
};

const formatLabel = (label) => (label ? label.replace(/_/g, ' ') : 'checked');

const EMPTY_COUNTS = { passed: 0, failed: 0, errors: 0, skipped: 0, total: 0 };

const buildTestRunRecord = (data, testsCode, appliedFix) => {
  const counts = data.counts || { ...EMPTY_COUNTS };
  const exitCode = data.exit_code !== undefined ? data.exit_code : data.return_code;
  const verifiedPassed = Boolean(
    data.passed === true &&
      data.status === 'passed' &&
      exitCode === 0 &&
      counts.failed === 0 &&
      counts.errors === 0 &&
      counts.passed > 0
  );
  return {
    ...data,
    passed: verifiedPassed,
    return_code: exitCode ?? null,
    testsCode: testsCode ?? data.testsCode ?? data.generated_tests ?? '',
    appliedFix,
    requestedAt: Date.now(),
  };
};

// Last-resort client-side fallback if the backend /fix endpoint is unreachable.
const applyLocalFallbackFix = (code, label) => {
  let fixed = code;

  if (label === 'syntax_error') {
    fixed = fixed.replace(
      /^(\s*(?:def|class|if|elif|else|for|while|try|except|finally|with)\b[^\n:]*?)\s*$/gm,
      '$1:'
    );
  } else if (label === 'logic_bug') {
    fixed = fixed.replace(
      /^(\s*)([A-Za-z_]\w*)\s*\+\s*([A-Za-z_]\w*|\d+)\s*$/gm,
      '$1$2 += $3'
    );
  } else if (label === 'index_key_error') {
    fixed = fixed.replace(
      /\b([A-Za-z_]\w*)\[\s*len\(\s*\1\s*\)\s*\]/g,
      '$1[len($1) - 1]'
    );
  } else if (label === 'type_error') {
    fixed = fixed.replace(
      /(["'][^"'\n]*["']\s*\+\s*)(?!\s*str\s*\()([A-Za-z_]\w*)/g,
      '$1str($2)'
    );
    fixed = fixed.replace(
      /(?<!str\()\b([A-Za-z_]\w*)(\s*\+\s*["'][^"'\n]*["'])/g,
      'str($1)$2'
    );
  }

  return { fixedCode: fixed, applied: fixed !== code };
};

function App() {
  const defaultSample = getSampleById(DEFAULT_SAMPLE_ID) || SAMPLES[0];

  const [language, setLanguage] = useState(getInitialLanguage);
  const t = STRINGS[language] || STRINGS.en;
  const languageRef = useRef(language);
  languageRef.current = language;

  const [codeContent, setCodeContent] = useState(defaultSample.code);
  const codeRef = useRef(codeContent);
  codeRef.current = codeContent;

  const [testCode, setTestCode] = useState(defaultSample.testCode);
  const [testSource, setTestSource] = useState(null);
  const [testGenerationError, setTestGenerationError] = useState('');
  const [activeSampleId, setActiveSampleId] = useState(defaultSample.id);
  const [question, setQuestion] = useState('');

  const [systemStatus, setSystemStatus] = useState(null);
  const [detectionResult, setDetectionResult] = useState(null);
  const [mentorResponse, setMentorResponse] = useState(null);
  const [suspectedLines, setSuspectedLines] = useState([]);
  const [editorError, setEditorError] = useState('');
  const [testRun, setTestRun] = useState(null);
  const [statusBanner, setStatusBanner] = useState(null);

  const [isAnalyzing, setIsAnalyzing] = useState(false);
  const [isRunningTests, setIsRunningTests] = useState(false);
  const [isGeneratingTests, setIsGeneratingTests] = useState(false);
  const [isApplyingFix, setIsApplyingFix] = useState(false);
  const [baseAvatarState, setBaseAvatarState] = useState('idle');

  const fixedSinceRunRef = useRef(false);
  const generationTokenRef = useRef(0);
  const speechActivityRef = useRef({ speaking: false, boundaryTick: 0 });

  const speech = useSpeech({ uiLanguage: language, activityRef: speechActivityRef });

  const handleSpeechFinal = useCallback((text) => {
    setQuestion((previous) => (previous.trim() ? `${previous.trim()} ${text}` : text));
    setStatusBanner({
      kind: 'info',
      text: (STRINGS[languageRef.current] || STRINGS.en).questionCaptured,
    });
  }, []);

  const stt = useSpeechRecognition({ onFinal: handleSpeechFinal });

  useEffect(() => {
    try {
      window.localStorage.setItem('mentor-language', language);
    } catch {
      // ignore storage failures
    }
  }, [language]);

  useEffect(() => {
    checkHealth()
      .then((status) => setSystemStatus(status))
      .catch(() => setSystemStatus({ status: 'unreachable' }));
  }, []);

  const isSpeaking = speech.speaking;
  const avatarState = isAnalyzing
    ? 'thinking'
    : isSpeaking && baseAvatarState !== 'success'
      ? 'explaining'
      : baseAvatarState;

  const clearTestPanel = useCallback(() => {
    generationTokenRef.current += 1;
    setTestCode('');
    setTestRun(null);
    setTestSource(null);
    setTestGenerationError('');
    setIsGeneratingTests(false);
  }, []);

  const resetResults = useCallback(() => {
    clearTestPanel();
    setDetectionResult(null);
    setMentorResponse(null);
    setSuspectedLines([]);
    setEditorError('');
    setStatusBanner(null);
    setBaseAvatarState('idle');
    fixedSinceRunRef.current = false;
  }, [clearTestPanel]);

  const handleSelectSample = useCallback((sampleId) => {
    const sample = getSampleById(sampleId);
    if (!sample) return;
    speech.stop();
    if (stt.listening) stt.stop();
    resetResults();
    setActiveSampleId(sample.id);
    setCodeContent(sample.code);
    codeRef.current = sample.code;
    setTestCode(sample.testCode);
    setQuestion('');
  }, [resetResults, speech, stt]);

  const handleCodeChange = useCallback((nextCode) => {
    setCodeContent(nextCode);
    codeRef.current = nextCode;
    setActiveSampleId(null);
    // Any edit invalidates previous analysis AND the previous Pytest panel.
    resetResults();
  }, [resetResults]);

  const handleTestCodeChange = useCallback((event) => {
    setTestCode(event.target.value);
    setTestRun(null);
    setTestGenerationError('');
  }, []);

  const handleLanguageChange = useCallback((nextLanguage) => {
    if (nextLanguage === languageRef.current) return;
    setLanguage(nextLanguage);
    speech.stop();
    if (stt.listening) stt.stop();
    setStatusBanner(null);
  }, [speech, stt]);

  const handleToggleMic = useCallback(() => {
    if (!stt.supported) return;
    if (stt.listening) {
      stt.stop();
      return;
    }
    speech.stop();
    stt.start(languageRef.current);
  }, [speech, stt]);

  /**
   * Generate pytest tests for `targetCode` ONLY (no execution). Tests are
   * executed exclusively when the user clicks "Run Tests".
   * Bumps the generation token so stale LLM replies are ignored after edits.
   */
  const runTestGeneration = async (targetCode, lang) => {
    const strings = STRINGS[languageRef.current] || STRINGS.en;
    generationTokenRef.current += 1;
    const token = generationTokenRef.current;
    setIsGeneratingTests(true);
    setTestGenerationError('');
    setTestCode('');
    setTestRun(null);
    setTestSource(null);

    try {
      const data = await generateTests(targetCode, lang, 5);
      if (generationTokenRef.current !== token) return null;
      setTestCode(data.generated_tests || '');
      setTestSource(data.source || null);
      setIsGeneratingTests(false);
      return data;
    } catch (error) {
      if (generationTokenRef.current !== token) return null;
      const errorMsg = handleApiError(error);
      setTestCode('');
      setTestRun(null);
      setTestGenerationError(`${strings.testGenerationFailed} ${errorMsg}`);
      setIsGeneratingTests(false);
      return null;
    }
  };

  const handleGenerateTests = async () => {
    const strings = STRINGS[languageRef.current] || STRINGS.en;
    if (!codeContent.trim()) {
      setStatusBanner({ kind: 'error', text: strings.enterCode });
      return;
    }
    speech.stop();
    if (stt.listening) stt.stop();
    await runTestGeneration(codeContent, languageRef.current);
  };

  const handleAnalyzeCode = async () => {
    const strings = STRINGS[languageRef.current] || STRINGS.en;
    if (!codeContent.trim()) {
      setStatusBanner({ kind: 'error', text: strings.enterCode });
      return;
    }

    if (stt.listening) stt.stop();
    speech.stop();

    setIsAnalyzing(true);
    setDetectionResult(null);
    setMentorResponse(null);
    setSuspectedLines([]);
    setEditorError('');
    setStatusBanner(null);
    setBaseAvatarState('idle');
    fixedSinceRunRef.current = false;
    // Reset the Pytest Runner immediately: never keep old tests/results.
    // No tests are generated or executed here: the user decides explicitly
    // when to click "Generate tests" then "Run Tests".
    clearTestPanel();

    const analyzedCode = codeContent;
    const lang = languageRef.current;

    try {
      // 1. CodeBERT detector (or TF-IDF fallback) + Python AST static analysis
      const detection = await analyzeCode(analyzedCode, true, 3);
      setDetectionResult(detection);

      // 2. Syntax errors: static AST returns exact line; still try RAG mentor
      if (detection.static_analysis && detection.static_analysis.valid_syntax === false) {
        const diagnostic = detection.static_analysis.diagnostics?.[0] || {};
        const line = diagnostic.line || null;
        setSuspectedLines(line ? [line] : []);
        setEditorError(
          `${diagnostic.kind || 'SyntaxError'}: ${diagnostic.message || ''}`.trim()
        );
        setBaseAvatarState('pointing_error');

        try {
          const mentorData = await getMentorHelp(
            analyzedCode,
            question.trim() || null,
            true,
            3,
            5,
            lang
          );
          setMentorResponse(mentorData);
          const spoken =
            mentorData.spoken_text ||
            mentorData.analysis?.spoken_text ||
            strings.syntaxSpoken.replace('{line}', line || '?');
          if (mentorData.detection?.suspected_lines?.length) {
            setSuspectedLines((previous) =>
              Array.from(
                new Set([
                  ...previous,
                  ...(Array.isArray(mentorData.detection?.suspected_lines)
                    ? mentorData.detection.suspected_lines
                    : []),
                ])
              ).sort((a, b) => a - b)
            );
          }
          speech.speak(spoken, { language: mentorData.language || lang });
        } catch {
          speech.speak(strings.syntaxSpoken.replace('{line}', line || '?'), {
            language: lang,
          });
        }
        return;
      }

      if (detection.model_available === false) {
        setStatusBanner({ kind: 'error', text: strings.modelUnavailable });
        setBaseAvatarState('idle');
        return;
      }

      const detectedLines = Array.from(
        new Set([
          ...(Array.isArray(detection.suspected_lines) ? detection.suspected_lines : []),
          ...(Array.isArray(detection.ast_hint_lines) ? detection.ast_hint_lines : []),
        ])
      ).sort((a, b) => a - b);
      setSuspectedLines(detectedLines);

      // 3. Defect detected or question asked: RAG explanation + spoken_text
      if (detection.has_defect || question.trim()) {
        setBaseAvatarState(detection.has_defect ? 'pointing_error' : 'success');

        const mentorData = await getMentorHelp(
          analyzedCode,
          question.trim() || null,
          true,
          3,
          5,
          lang
        );
        setMentorResponse(mentorData);

        const mergedLines = Array.from(
          new Set([
            ...(Array.isArray(mentorData.detection?.suspected_lines)
              ? mentorData.detection.suspected_lines
              : []),
            ...detectedLines,
          ])
        ).sort((a, b) => a - b);
        setSuspectedLines(mergedLines);
        setBaseAvatarState(
          detection.has_defect || (mentorData.detection?.has_defect ?? false)
            ? 'pointing_error'
            : 'success'
        );

        const spoken =
          mentorData.spoken_text ||
          mentorData.analysis?.spoken_text ||
          strings.questionSpokenDefault;
        speech.speak(spoken, { language: mentorData.language || lang });
      } else {
        // Clean code without question
        setBaseAvatarState('success');
        setStatusBanner({ kind: 'success', text: strings.cleanMessage });
        speech.speak(strings.cleanSpoken, { language: lang });
      }
    } catch (error) {
      const errorMsg = handleApiError(error);
      setStatusBanner({ kind: 'error', text: errorMsg });
      setBaseAvatarState('idle');
      speech.speak(strings.errorSpoken, { language: lang });
    } finally {
      setIsAnalyzing(false);
    }
  };

  const handleRunTests = async () => {
    const strings = STRINGS[languageRef.current] || STRINGS.en;
    if (!codeContent.trim() || !testCode.trim()) {
      setStatusBanner({ kind: 'error', text: strings.testCodeRequired });
      return;
    }

    speech.stop();
    setIsRunningTests(true);
    setStatusBanner(null);

    const appliedFix = fixedSinceRunRef.current;
    try {
      const res = await runTests(codeContent, testCode, 5);
      const record = buildTestRunRecord(res, testCode, appliedFix);
      setTestRun(record);

      if (record.passed) {
        setBaseAvatarState('success');
        if (appliedFix) {
          setStatusBanner({ kind: 'success', text: strings.testsPassedAfterFix });
          speech.speak(strings.testsPassedAfterFixSpoken, { language: languageRef.current });
          fixedSinceRunRef.current = false;
        } else {
          setStatusBanner({ kind: 'success', text: strings.testsPassedBanner });
          speech.speak(strings.testsPassedSpoken, { language: languageRef.current });
        }
      } else {
        setBaseAvatarState('pointing_error');
        setStatusBanner({ kind: 'warning', text: strings.testsFailedBanner });
        speech.speak(strings.testsFailedSpoken, { language: languageRef.current });
      }
    } catch (error) {
      const errorMsg = handleApiError(error);
      setTestRun({
        status: 'failed',
        passed: false,
        return_code: null,
        exit_code: null,
        stdout: '',
        stderr: '',
        counts: { ...EMPTY_COUNTS },
        tests: [],
        testsCode: testCode,
        appliedFix,
        requestError: errorMsg,
        requestedAt: Date.now(),
      });
      setBaseAvatarState('pointing_error');
      setStatusBanner({ kind: 'error', text: `${strings.testRunFailed} ${errorMsg}` });
    } finally {
      setIsRunningTests(false);
    }
  };

  const handleApplyFix = async () => {
    const strings = STRINGS[languageRef.current] || STRINGS.en;
    if (!detectionResult || !detectionResult.has_defect) {
      setStatusBanner({ kind: 'warning', text: strings.fixNoDefect });
      return;
    }
    if (isApplyingFix) return;

    speech.stop();
    if (stt.listening) stt.stop();
    setIsApplyingFix(true);
    setStatusBanner(null);
    setTestGenerationError('');

    const currentCode = codeContent;
    const lang = languageRef.current;
    let fixInfo = null;
    let fixedCode = '';
    let requestError = null;

    try {
      fixInfo = await fixCode(currentCode, detectionResult, question.trim() || null, lang);
      const candidate = fixInfo.corrected_code || fixInfo.fixed_code || '';
      if (candidate.trim()) fixedCode = candidate;
    } catch (error) {
      requestError = error;
    }

    // Abort if the user edited the code while the LLM was working.
    if (codeRef.current !== currentCode) {
      setIsApplyingFix(false);
      return;
    }

    let usable = Boolean(fixedCode.trim()) && fixInfo?.valid_syntax !== false;
    if (!usable || fixedCode.trim() === currentCode.trim()) {
      const local = applyLocalFallbackFix(currentCode, detectionResult.predicted_label);
      if (local.applied) {
        fixedCode = local.fixedCode;
        usable = true;
        fixInfo = { ...(fixInfo || {}), source: 'local_fallback', valid_syntax: true };
      }
    }

    if (!usable || !fixedCode.trim() || fixedCode.trim() === currentCode.trim()) {
      const message =
        fixInfo?.message ||
        (requestError
          ? `${strings.fixFailed} ${handleApiError(requestError)}`
          : strings.fixNotChanged);
      setStatusBanner({ kind: 'warning', text: message });
      speech.speak(strings.manualFixSpoken, { language: lang });
      setIsApplyingFix(false);
      return;
    }

    const finalCode = fixedCode.endsWith('\n') ? fixedCode : `${fixedCode}\n`;
    codeRef.current = finalCode;
    setCodeContent(finalCode);
    setActiveSampleId(null);
    setSuspectedLines([]);
    setEditorError('');
    setDetectionResult(null);
    // Clear stale tests/results. Tests are NOT generated or run automatically:
    // the user must click "Generate tests" then "Run Tests".
    clearTestPanel();
    fixedSinceRunRef.current = true;
    setBaseAvatarState('idle');
    setStatusBanner({ kind: 'success', text: strings.fixAppliedBanner });
    speech.speak(strings.fixAppliedSpoken, { language: lang });
    setIsApplyingFix(false);
  };

  const canApplyFix = Boolean(detectionResult?.has_defect) || suspectedLines.length > 0;

  const detectorStatusLabel = useMemo(() => {
    if (!systemStatus) return '';
    if (systemStatus.detector_available) {
      return systemStatus.detector_model?.includes('codebert')
        ? 'CodeBERT + AST'
        : `${systemStatus.detector_model || 'Ready'} + AST`;
    }
    return 'AST only';
  }, [systemStatus]);

  const mentorExplanation =
    mentorResponse?.explanation ||
    mentorResponse?.analysis?.explanation ||
    mentorResponse?.analysis?.answer ||
    '';
  const mentorSpoken =
    mentorResponse?.spoken_text || mentorResponse?.analysis?.spoken_text || '';
  const mentorLanguage = mentorResponse?.language || language;
  const bannerText = typeof statusBanner?.text === 'string' ? statusBanner.text.trim() : '';

  return (
    <div className="app-container">
      <aside className="avatar-section">
        <div className="avatar-header">
          <span className="avatar-header-title">{t.workspaceLabel}</span>
          <span className="avatar-header-badge">3D · Live</span>
        </div>

        <Avatar3D
          state={avatarState}
          isSpeaking={isSpeaking}
          speechActivityRef={speechActivityRef}
          pointingLine={suspectedLines[0] || null}
        />

        <VoiceControl
          t={t}
          language={language}
          onLanguageChange={handleLanguageChange}
          avatarState={avatarState}
          isSpeaking={isSpeaking}
          muted={speech.muted}
          onToggleMute={speech.toggleMute}
          onStop={speech.stop}
          onReplay={speech.replay}
          canReplay={speech.hasSpeech}
          ttsSupported={speech.supported}
          voiceName={speech.activeVoiceName}
          sttSupported={stt.supported}
          listening={stt.listening}
          interim={stt.interim}
          sttError={stt.error}
          onToggleMic={handleToggleMic}
        />
      </aside>

      <main className="workspace-section">
        <header className="app-header">
          <div className="app-title-block">
            <h1>{t.appTitle}</h1>
            <p className="app-subtitle">{t.subtitle}</p>
          </div>

          {systemStatus && (
            <div className="status-pills">
              <span className={`pill ${systemStatus.status === 'ok' ? 'ok' : 'warn'}`}>
                {systemStatus.status === 'ok' ? t.connected : t.offline}
              </span>
              <span className={`pill ${systemStatus.detector_available ? 'ok' : 'warn'}`}>
                {t.detectorLabel}: {detectorStatusLabel}
              </span>
              <span className={`pill ${systemStatus.rag_data_ready ? 'ok' : 'warn'}`}>
                {t.ragLabel}: {systemStatus.rag_data_ready ? t.ready : t.notIndexed}
              </span>
              <span className={`pill ${systemStatus.status === 'ok' ? 'ok' : 'warn'}`}>
                {t.ollamaLabel}: {systemStatus.ollama_model || t.loading}
              </span>
            </div>
          )}
        </header>

        <CodeEditor
          code={codeContent}
          onChange={handleCodeChange}
          suspectedLines={suspectedLines}
          errorMessage={editorError}
          samples={SAMPLES}
          activeSampleId={activeSampleId}
          onSelectSample={handleSelectSample}
          t={t}
        />

        <div className="question-row">
          <input
            type="text"
            className="question-input"
            placeholder={stt.listening ? t.listeningPlaceholder : t.questionPlaceholder}
            value={question}
            onChange={(event) => setQuestion(event.target.value)}
            onKeyDown={(event) => {
              if (event.key === 'Enter' && !isAnalyzing && !isApplyingFix) handleAnalyzeCode();
            }}
            aria-label={t.questionPlaceholder}
          />
          {stt.listening && (
            <span className="question-listening-chip" role="status">
              <span className="mic-dot" />
              {stt.interim || `${t.listening}…`}
            </span>
          )}
        </div>

        <div className="controls">
          <button
            type="button"
            className="btn-primary"
            onClick={handleAnalyzeCode}
            disabled={isAnalyzing || isApplyingFix}
            data-testid="analyze-button"
          >
            <span className="btn-icon">{isAnalyzing ? '⏳' : '⚡'}</span>
            {isAnalyzing ? t.analyzing : t.analyze}
          </button>

          <button
            type="button"
            className="btn-success"
            onClick={handleApplyFix}
            disabled={!canApplyFix || isAnalyzing || isRunningTests || isApplyingFix || isGeneratingTests}
            data-testid="apply-fix-button"
          >
            <span className="btn-icon">{isApplyingFix ? '⏳' : '✓'}</span>
            {isApplyingFix ? t.fixing : t.applyFix}
          </button>
        </div>

        {statusBanner && bannerText && (
          <div
            className={`status-banner ${statusBanner.kind || 'info'}`}
            role={statusBanner.kind === 'error' ? 'alert' : 'status'}
            data-testid="status-banner"
          >
            <span className="status-banner-icon">
              {statusBanner.kind === 'success' && '✓'}
              {statusBanner.kind === 'error' && '✕'}
              {statusBanner.kind === 'warning' && '⚠'}
              {statusBanner.kind === 'info' && 'ℹ'}
            </span>
            <span className="status-banner-text">{bannerText}</span>
          </div>
        )}

        {detectionResult && (
          <section className="detection-card" data-testid="detection-card">
            <div className="detection-headline">
              <span className="detection-title">{t.detectionTitle}</span>
              <span
                className={`label-chip ${
                  detectionResult.has_defect ? 'defect' : 'clean'
                }`}
              >
                {formatLabel(detectionResult.predicted_label)}
              </span>
              {typeof detectionResult.confidence === 'number' && (
                <span className="confidence-value">
                  {t.confidence}: {Math.round(detectionResult.confidence * 100)}%
                </span>
              )}
            </div>

            {typeof detectionResult.confidence === 'number' && (
              <div className="confidence-track" aria-hidden="true">
                <div
                  className={`confidence-fill ${detectionResult.has_defect ? 'defect' : 'clean'}`}
                  style={{ width: `${Math.max(4, Math.round(detectionResult.confidence * 100))}%` }}
                />
              </div>
            )}

            <div className="detection-meta">
              <span className="meta-chip">
                {t.detectorLabel}:{' '}
                {detectionResult.model_name === 'python-ast' || !detectionResult.model_name
                  ? t.pythonAst
                  : `${detectionResult.model_name}${detectionResult.model_available ? ' + AST' : ''}`}
              </span>
              {detectionResult.static_analysis && (
                <span
                  className={`meta-chip ${
                    detectionResult.static_analysis.valid_syntax ? 'ok' : 'error'
                  }`}
                >
                  {t.staticAnalysisLabel}:{' '}
                  {detectionResult.static_analysis.valid_syntax
                    ? t.astValid
                    : t.astInvalid}
                </span>
              )}
              {suspectedLines.length > 0 && (
                <span className="meta-chip warning">
                  {t.suspectedLinesLabel}: {suspectedLines.join(', ')}
                </span>
              )}
            </div>

            {Array.isArray(detectionResult.ast_hints) && detectionResult.ast_hints.length > 0 && (
              <ul className="ast-hints">
                {detectionResult.ast_hints.map((hint, index) => (
                  <li key={index}>
                    <span className="ast-hint-label">AST</span>
                    <span>{hint}</span>
                  </li>
                ))}
              </ul>
            )}
          </section>
        )}

        <section className="pytest-panel">
          <div className="panel-header">
            <div>
              <h2>{t.pytestTitle}</h2>
              <p className="panel-subtitle">{t.pytestSubtitle}</p>
            </div>
            <div className="pytest-actions">
              <button
                type="button"
                className="btn-generate-tests"
                onClick={handleGenerateTests}
                disabled={isGeneratingTests || isAnalyzing || isApplyingFix}
                data-testid="generate-tests-button"
              >
                {isGeneratingTests ? `⏳ ${t.generatingTests}` : `✨ ${t.generateTests}`}
              </button>
              <button
                type="button"
                className="btn-run-tests"
                onClick={handleRunTests}
                disabled={
                  isRunningTests ||
                  isGeneratingTests ||
                  isApplyingFix ||
                  isAnalyzing ||
                  !testCode.trim()
                }
                data-testid="run-tests-button"
              >
                {isRunningTests ? t.runningTests : `▶ ${t.runTests}`}
              </button>
            </div>
          </div>

          <div className="test-editor-block">
            <div className="test-editor-label-row">
              <label className="field-label" htmlFor="pytest-code">
                {t.generatedTests}
              </label>
              {testSource && (
                <span className="meta-chip" data-testid="test-source-chip">
                  {testSource === 'llm' ? t.testSourceLlm : t.testSourceFallback}
                </span>
              )}
            </div>
            <textarea
              id="pytest-code"
              className="test-textarea"
              value={testCode}
              onChange={handleTestCodeChange}
              placeholder={t.testPlaceholder}
              disabled={isGeneratingTests || isApplyingFix}
              rows={6}
              spellCheck="false"
              autoComplete="off"
              autoCorrect="off"
              wrap="off"
              aria-busy={isGeneratingTests}
            />
            {isGeneratingTests && (
              <div className="test-generation-status" role="status">
                <span className="mini-spinner" aria-hidden="true" />
                {t.generatingTests}
              </div>
            )}
            {testGenerationError && (
              <div className="test-generation-error" role="alert">
                {testGenerationError}
              </div>
            )}
            {testSource && testCode && !testRun && !isGeneratingTests && (
              <div className="test-generation-hint" role="status">
                {t.testsGeneratedHint}
              </div>
            )}
          </div>

          {testRun && <TestResults testRun={testRun} t={t} />}
        </section>

        {mentorResponse && (
          <section className="mentor-response" data-testid="mentor-response">
            <div className="panel-header">
              <h2>{t.analysisTitle}</h2>
              <div className="mentor-meta">
                <span className="meta-chip">{mentorResponse.model || 'llama3.2'}</span>
                <span className="meta-chip">{mentorLanguage === 'fr' ? 'FR' : 'EN'}</span>
              </div>
            </div>

            <MarkdownView>{mentorExplanation}</MarkdownView>

            {mentorSpoken && (
              <div className="spoken-card">
                <div className="spoken-header">
                  <span className="spoken-label">🔊 {t.oralVersion}</span>
                  <button
                    type="button"
                    className="link-btn"
                    onClick={() => speech.speak(mentorSpoken, { language: mentorLanguage })}
                  >
                    {t.replayVoice}
                  </button>
                </div>
                <p className="spoken-text">{mentorSpoken}</p>
              </div>
            )}

            <div className="sources-block">
              <h3>{t.sourcesTitle}</h3>
              {mentorResponse.sources && mentorResponse.sources.length > 0 ? (
                <ul className="sources-list">
                  {mentorResponse.sources.map((source, index) => (
                    <li key={`${source.id}-${index}`}>
                      <span className="source-id">{source.id}</span>
                      <span className="source-title">{source.title}</span>
                      {source.url && (
                        <a
                          href={source.url}
                          target="_blank"
                          rel="noopener noreferrer"
                          className="source-link"
                        >
                          docs.python.org ↗
                        </a>
                      )}
                    </li>
                  ))}
                </ul>
              ) : (
                <p className="no-sources">{t.noSources}</p>
              )}
            </div>
          </section>
        )}
      </main>
    </div>
  );
}

export default App;
