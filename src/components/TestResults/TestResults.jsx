import React from 'react';
import './TestResults.css';

const normalizeCounts = (counts, tests, passedFallback) => {
  if (counts) {
    return {
      passed: counts.passed || 0,
      failed: counts.failed || 0,
      errors: counts.errors || 0,
      skipped: counts.skipped || 0,
      total: counts.total || 0,
    };
  }
  const derived = { passed: 0, failed: 0, errors: 0, skipped: 0, total: 0 };
  (tests || []).forEach((test) => {
    const status = (test.status || '').toUpperCase();
    if (status === 'PASSED') derived.passed += 1;
    else if (status === 'FAILED') derived.failed += 1;
    else if (status === 'ERROR') derived.errors += 1;
    else derived.skipped += 1;
  });
  derived.total = derived.passed + derived.failed + derived.errors + derived.skipped;
  if (derived.total === 0 && passedFallback) derived.passed = 1;
  if (derived.total === 0 && passedFallback) derived.total = 1;
  return derived;
};

const TestResults = ({ testRun, t }) => {
  if (!testRun) return null;

  const counts = normalizeCounts(testRun.counts, testRun.tests, testRun.passed);
  const tests = testRun.tests || [];
  const rawOutput = [testRun.stdout, testRun.stderr].filter(Boolean).join('\n').trim();

  // A run is only considered passed with real backend evidence.
  const verifiedPassed =
    testRun.passed === true &&
    testRun.status === 'passed' &&
    testRun.return_code === 0 &&
    counts.failed === 0 &&
    counts.errors === 0 &&
    counts.passed > 0;

  const statusKey =
    testRun.status === 'timeout'
      ? 'statusTimeout'
      : verifiedPassed
        ? 'statusPassed'
        : 'statusFailed';
  const statusClass = verifiedPassed ? 'passed' : 'failed';
  const statusLabel = t[statusKey];

  return (
    <div className={`test-results-container ${statusClass}`} data-testid="test-results">
      <div className="test-results-header">
        <div className="test-results-title">
          <h3>{t.executedTests}</h3>
          <span className={`test-status-chip ${statusClass}`}>{statusLabel}</span>
        </div>
        <div className="test-counts" aria-label="pytest counters">
          <span className="count-chip passed">
            <strong>{counts.passed}</strong> {t.passedCount}
          </span>
          <span className="count-chip failed">
            <strong>{counts.failed}</strong> {t.failedCount}
          </span>
          {counts.errors > 0 && (
            <span className="count-chip errors">
              <strong>{counts.errors}</strong> {t.errorsCount}
            </span>
          )}
          {counts.skipped > 0 && (
            <span className="count-chip skipped">
              <strong>{counts.skipped}</strong> {t.skippedCount}
            </span>
          )}
          <span className="count-chip total">
            <strong>{counts.total}</strong> {t.totalTests}
          </span>
          {typeof testRun.duration_seconds === 'number' && (
            <span className="count-chip duration">{testRun.duration_seconds.toFixed(2)}s</span>
          )}
        </div>
      </div>

      {testRun.status === 'timeout' && (
        <div className="test-timeout-note">{t.timeoutNote}</div>
      )}

      {testRun.requestError && (
        <div className="test-request-error" role="alert">
          <strong>{t.testRunFailed}</strong>
          <span>{testRun.requestError}</span>
        </div>
      )}

      {tests.length > 0 && (
        <div className="test-list">
          {tests.map((test, index) => {
            const upper = (test.status || '').toUpperCase();
            const passed = upper === 'PASSED';
            const skipped = upper === 'SKIPPED';
            return (
              <div
                key={`${test.node_id || test.name}-${index}`}
                className={`test-item ${passed ? 'passed' : skipped ? 'skipped' : 'failed'}`}
              >
                <span className="test-item-icon">{passed ? '✓' : skipped ? '–' : '✗'}</span>
                <span className="test-item-name">{test.name}</span>
                <span className={`test-item-status ${passed ? 'passed' : skipped ? 'skipped' : 'failed'}`}>
                  {t.statusMap?.[upper] || upper}
                </span>
              </div>
            );
          })}
        </div>
      )}

      {testRun.testsCode && (
        <div className="test-evidence-block">
          <div className="test-evidence-label">{t.generatedTests}</div>
          <pre className="test-code-block">{testRun.testsCode}</pre>
        </div>
      )}

      <div className="test-evidence-block">
        <div className="test-evidence-label">{t.pytestOutput}</div>
        {rawOutput ? (
          <pre className="pytest-output">{rawOutput}</pre>
        ) : (
          <div className="test-output-empty">{t.noPytestOutput}</div>
        )}
      </div>

      {verifiedPassed && (
        <div className="success-banner">
          <span className="success-icon">✓</span>
          <span>{testRun.appliedFix ? t.testsPassedAfterFix : t.testsPassedBanner}</span>
        </div>
      )}
    </div>
  );
};

export default TestResults;
