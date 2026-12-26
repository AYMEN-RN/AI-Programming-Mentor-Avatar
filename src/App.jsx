import React, { useState, useEffect } from 'react';
import Avatar3D from './components/Avatar3D/Avatar3D';
import CodeEditor from './components/CodeEditor/CodeEditor';
import TestResults from './components/TestResults/TestResults';
import VoiceControl from './components/VoiceSystem/VoiceControl';
import './App.css';

function App() {
  const [codeContent, setCodeContent] = useState(`def calculate_sum(numbers):
    total = 0
    for num in numbers:
        total + num  # Error: Missing assignment operator
    return total

# Test the function
result = calculate_sum([1, 2, 3, 4, 5])
print(f"Sum: {result}")`);

  const [errorLine, setErrorLine] = useState(4);
  const [avatarEmotion, setAvatarEmotion] = useState('neutral');
  const [avatarSpeaking, setAvatarSpeaking] = useState(false);
  const [testResults, setTestResults] = useState(null);
  const [errorMessage, setErrorMessage] = useState('');

  // Load voices on mount
  useEffect(() => {
    console.log('🎬 App started, loading voices...');
    
    const loadVoices = () => {
      const voices = window.speechSynthesis.getVoices();
      console.log(`✓ ${voices.length} voices loaded`);
      
      if (voices.length > 0) {
        console.log('🔍 LOCAL English voices:');
        voices.forEach((v, i) => {
          if (v.lang.startsWith('en') && v.localService) {
            console.log(`  ✓ ${i}: ${v.name} (${v.lang}) - LOCAL`);
          }
        });
        
        console.log('🌐 ONLINE English voices:');
        voices.forEach((v, i) => {
          if (v.lang.startsWith('en') && !v.localService) {
            console.log(`  ⚠️ ${i}: ${v.name} (${v.lang}) - ONLINE (may fail)`);
          }
        });
      }
    };
    
    loadVoices();
    
    if (window.speechSynthesis.onvoiceschanged !== undefined) {
      window.speechSynthesis.onvoiceschanged = loadVoices;
    }
  }, []);

  const handleAnalyzeCode = async () => {
    setAvatarEmotion('thinking');
    
    // Simulate API call to backend (Student 3's work)
    setTimeout(() => {
      const mockResults = {
        hasError: true,
        errorLine: 4,
        errorType: 'SyntaxError',
        errorDescription: 'Missing assignment operator. You used "total + num" instead of "total += num"',
        suggestion: 'Change line 4 to: total += num',
        tests: [
          { name: 'test_calculate_sum_positive', passed: false, message: 'Expected 15, got 0' },
          { name: 'test_calculate_sum_empty', passed: true, message: 'Passed' },
          { name: 'test_calculate_sum_negative', passed: false, message: 'Expected -10, got 0' }
        ]
      };

      setErrorLine(mockResults.errorLine);
      setTestResults(mockResults.tests);
      setErrorMessage(mockResults.errorDescription);
      setAvatarEmotion('explaining');
      
      // Trigger speech
      speakExplanation(mockResults.errorDescription);
    }, 2000);
  };

  const speakExplanation = (text) => {
    console.log('🔊 speakExplanation called with:', text);
    
    window.speechSynthesis.cancel();
    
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
    
    console.log(`📝 Text divided into ${chunks.length} chunk(s)`);
    
    setAvatarSpeaking(true);
    
    const speakChunk = (chunkIndex) => {
      if (chunkIndex >= chunks.length) {
        console.log('✅ All chunks have been spoken');
        setAvatarSpeaking(false);
        setAvatarEmotion('happy');
        return;
      }
      
      const chunk = chunks[chunkIndex];
      console.log(`🗣️ Chunk ${chunkIndex + 1}/${chunks.length}: "${chunk}"`);
      
      const utterance = new SpeechSynthesisUtterance(chunk);
      
      utterance.lang = 'en-US';
      utterance.rate = 1.0;
      utterance.pitch = 1.0;
      utterance.volume = 1.0;
      
      utterance.onstart = () => {
        console.log(`▶️ Playing chunk ${chunkIndex + 1}`);
      };
      
      utterance.onend = () => {
        console.log(`✓ Chunk ${chunkIndex + 1} completed`);
        setTimeout(() => speakChunk(chunkIndex + 1), 100);
      };
      
      utterance.onerror = (event) => {
        console.error(`❌ Error chunk ${chunkIndex + 1}:`, event.error);
        setAvatarSpeaking(false);
        
        if (event.error === 'synthesis-failed') {
          alert('Voice synthesis error.\n\nPossible solutions:\n• Close ALL tabs and reopen\n• Restart browser\n• Use Chrome or Edge');
        }
      };
      
      const voices = window.speechSynthesis.getVoices();
      console.log(`📢 Available voices: ${voices.length}`);
      
      if (voices.length > 0) {
        // Find LOCAL English voice (you have Microsoft Hazel/Susan)
        let voice = voices.find(v => 
          v.lang.startsWith('en') && 
          v.localService === true &&
          !v.name.includes('Online')
        );
        
        if (!voice) {
          console.warn('⚠️ No local English voice, trying online...');
          voice = voices.find(v => v.lang.startsWith('en'));
        }
        
        if (!voice) {
          voice = voices.find(v => v.localService === true);
        }
        
        if (!voice) {
          voice = voices[0];
        }
        
        if (voice) {
          utterance.voice = voice;
          const type = voice.localService ? 'LOCAL' : 'ONLINE';
          console.log(`🎙️ Voice: ${voice.name} (${voice.lang}) [${type}]`);
        }
      }
      
      window.speechSynthesis.speak(utterance);
    };
    
    setTimeout(() => {
      speakChunk(0);
    }, 100);
  };

  const handleFixCode = () => {
    const fixedCode = codeContent.replace('total + num', 'total += num');
    setCodeContent(fixedCode);
    setErrorLine(null);
    setAvatarEmotion('happy');
    
    setTimeout(() => {
      const passedResults = {
        tests: [
          { name: 'test_calculate_sum_positive', passed: true, message: 'Passed' },
          { name: 'test_calculate_sum_empty', passed: true, message: 'Passed' },
          { name: 'test_calculate_sum_negative', passed: true, message: 'Passed' }
        ]
      };
      setTestResults(passedResults.tests);
      speakExplanation('Excellent! All tests are now passing. Your code is correct.');
    }, 1000);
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
          isSpeaking={avatarSpeaking}
        />
      </div>
      
      <div className="workspace-section">
        <div className="header">
          <h1>AI Programming Mentor</h1>
        </div>
        
        <CodeEditor 
          code={codeContent}
          onChange={setCodeContent}
          highlightLine={errorLine}
          errorMessage={errorMessage}
        />
        
        <div className="controls">
          <button className="btn-primary" onClick={handleAnalyzeCode}>
            <span className="btn-icon">⚡</span>
            Analyze Code
          </button>
          <button className="btn-success" onClick={handleFixCode} disabled={!errorLine}>
            <span className="btn-icon">✓</span>
            Apply Fix
          </button>
          <button 
            className="btn-test" 
            onClick={() => speakExplanation('Hello! Voice test. If you hear this, the voice system is working.')}
          >
            <span className="btn-icon">♪</span>
            Test Voice
          </button>
        </div>
        
        {testResults && (
          <TestResults results={testResults} />
        )}
      </div>
    </div>
  );
}

export default App;
