import React from 'react';
import './TestResults.css';

const TestResults = ({ results }) => {
  const passedCount = results.filter(test => test.passed).length;
  const totalCount = results.length;
  const allPassed = passedCount === totalCount;

  return (
    <div className="test-results-container">
      <div className="test-header">
        <h3>Résultats des Tests</h3>
        <div className={`test-summary ${allPassed ? 'all-passed' : 'some-failed'}`}>
          {passedCount} / {totalCount} Réussis
        </div>
      </div>
      
      <div className="test-list">
        {results.map((test, index) => (
          <div
            key={index}
            className={`test-item ${test.passed ? 'passed' : 'failed'}`}
          >
            <div className="test-icon">
              {test.passed ? '✓' : '✗'}
            </div>
            <div className="test-details">
              <div className="test-name">{test.name}</div>
              <div className="test-message">{test.message}</div>
            </div>
            <div className="test-status">
              {test.passed ? 'RÉUSSI' : 'ÉCHOUÉ'}
            </div>
          </div>
        ))}
      </div>
      
      {allPassed && (
        <div className="success-banner">
          <span className="success-icon">✓</span>
          <span>Tous les tests sont réussis ! Excellent travail !</span>
        </div>
      )}
    </div>
  );
};

export default TestResults;
