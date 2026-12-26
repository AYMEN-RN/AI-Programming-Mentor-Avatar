import React from 'react';

function App() {
  return (
    <div style={{ 
      display: 'flex', 
      justifyContent: 'center', 
      alignItems: 'center', 
      height: '100vh',
      flexDirection: 'column',
      gap: '20px'
    }}>
      <h1 style={{ color: 'white', fontSize: '3rem' }}>✅ React is Working!</h1>
      <p style={{ color: 'white', fontSize: '1.5rem' }}>
        If you see this, the basic setup is correct.
      </p>
      <p style={{ color: 'white' }}>
        Now checking why the full app doesn't load...
      </p>
    </div>
  );
}

export default App;
