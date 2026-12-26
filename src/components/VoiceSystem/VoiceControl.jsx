import React, { useState } from 'react';
import './VoiceControl.css';

const VoiceControl = ({ onSpeak, isSpeaking }) => {
  const [text, setText] = useState('');
  const [voicesLoaded, setVoicesLoaded] = useState(false);

  // Load voices
  React.useEffect(() => {
    console.log('🔄 Loading voices...');
    
    const loadVoices = () => {
      const voices = window.speechSynthesis.getVoices();
      console.log('📢 Voices loaded:', voices.length);
      
      if (voices.length > 0) {
        setVoicesLoaded(true);
        console.log('✅ Available voices:');
        voices.forEach((voice, i) => {
          console.log(`  ${i}: ${voice.name} (${voice.lang})`);
        });
        
        const enVoices = voices.filter(v => v.lang.startsWith('en'));
        console.log(`🇬🇧 English voices found: ${enVoices.length}`);
      } else {
        console.warn('⚠️ No voices loaded yet');
      }
    };
    
    // Try to load voices
    loadVoices();
    
    // Some browsers need this event
    if (window.speechSynthesis.onvoiceschanged !== undefined) {
      console.log('👂 Listening to onvoiceschanged event');
      window.speechSynthesis.onvoiceschanged = loadVoices;
    }
    
    // Fallback: try again after a delay
    setTimeout(() => {
      console.log('🔄 Reloading voices (fallback)');
      loadVoices();
    }, 500);
  }, []);

  const handleSpeak = () => {
    if (text.trim()) {
      onSpeak(text);
    }
  };

  const handleStop = () => {
    window.speechSynthesis.cancel();
  };

  const presetMessages = [
    "Let me explain this error.",
    "I found a problem in your code at line 4.",
    "Excellent work! All tests are passing now.",
    "Don't worry, this is a common mistake for beginners."
  ];

  return (
    <div className="voice-control-panel">
      <div className="voice-header">
        <span>Voice Control</span>
        {isSpeaking && (
          <div className="speaking-indicator">
            <span className="wave"></span>
            <span className="wave"></span>
            <span className="wave"></span>
            Speaking...
          </div>
        )}
        {!voicesLoaded && (
          <div style={{ fontSize: '0.75rem', color: '#ff6b6b', fontWeight: 500 }}>
            Loading voices...
          </div>
        )}
      </div>
      
      <div className="voice-input-group">
        <textarea
          className="voice-input"
          placeholder="Enter the text for the avatar to speak..."
          value={text}
          onChange={(e) => setText(e.target.value)}
          rows="2"
        />
        
        <div className="voice-controls">
          <button
            className="voice-btn speak-btn"
            onClick={handleSpeak}
            disabled={isSpeaking || !text.trim()}
          >
            Speak
          </button>
          <button
            className="voice-btn stop-btn"
            onClick={handleStop}
            disabled={!isSpeaking}
          >
            Stop
          </button>
        </div>
      </div>

      <div className="preset-messages">
        <div className="preset-label">Quick Phrases:</div>
        {presetMessages.map((msg, index) => (
          <button
            key={index}
            className="preset-btn"
            onClick={() => onSpeak(msg)}
            disabled={isSpeaking}
          >
            {msg}
          </button>
        ))}
      </div>
    </div>
  );
};

export default VoiceControl;
