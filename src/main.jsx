import React from 'react';
import ReactDOM from 'react-dom/client';
import App from './App';
import './index.css';

// Add error handling
try {
  const root = document.getElementById('root');
  if (!root) {
    console.error('Root element not found!');
  } else {
    ReactDOM.createRoot(root).render(
      <React.StrictMode>
        <App />
      </React.StrictMode>,
    );
  }
} catch (error) {
  console.error('Error mounting React:', error);
  document.body.innerHTML = `
    <div style="color: white; padding: 20px; font-family: Arial;">
      <h1>Error Loading App</h1>
      <pre>${error.toString()}</pre>
    </div>
  `;
}
