import React, { useState } from 'react';
import './App.css';

function App() {
  const [message, setMessage] = useState('App is working!');
  
  return (
    <div className="app-container" style={{ padding: '40px' }}>
      <div style={{ background: 'white', padding: '40px', borderRadius: '20px' }}>
        <h1 style={{ color: '#667eea' }}>🤖 AI Programming Mentor Avatar</h1>
        <p style={{ fontSize: '1.2rem', marginTop: '20px' }}>{message}</p>
        
        <button 
          onClick={() => setMessage('Button clicked! React works!')}
          style={{
            background: '#667eea',
            color: 'white',
            padding: '15px 30px',
            border: 'none',
            borderRadius: '10px',
            fontSize: '1rem',
            cursor: 'pointer',
            marginTop: '20px'
          }}
        >
          Test Click
        </button>
        
        <div style={{ marginTop: '30px', textAlign: 'left' }}>
          <h3>✅ Checklist:</h3>
          <ul>
            <li>✅ React is loading</li>
            <li>✅ CSS is loading</li>
            <li>✅ State management works</li>
            <li>✅ Events work</li>
          </ul>
          
          <p style={{ marginTop: '20px', color: '#666' }}>
            Now we need to test Three.js components...
          </p>
        </div>
      </div>
    </div>
  );
}

export default App;
