import { useCallback, useEffect, useRef, useState } from 'react';
import { getSpeechRecognitionLang } from '../i18n';

/**
 * Microphone input through the Web Speech API (SpeechRecognition).
 * Falls back gracefully when the browser does not support it.
 */
export const useSpeechRecognition = ({ onFinal } = {}) => {
  const RecognitionClass =
    typeof window !== 'undefined'
      ? window.SpeechRecognition || window.webkitSpeechRecognition
      : null;
  const [supported] = useState(Boolean(RecognitionClass));
  const [listening, setListening] = useState(false);
  const [interim, setInterim] = useState('');
  const [error, setError] = useState(null);

  const recognitionRef = useRef(null);
  const finalCallbackRef = useRef(onFinal);
  finalCallbackRef.current = onFinal;

  const stop = useCallback(() => {
    const recognition = recognitionRef.current;
    if (recognition) {
      try {
        recognition.onresult = null;
        recognition.onerror = null;
        recognition.onend = null;
        recognition.stop();
      } catch {
        try {
          recognition.abort();
        } catch {
          // ignore
        }
      }
    }
    recognitionRef.current = null;
    setListening(false);
    setInterim('');
  }, []);

  useEffect(() => () => {
    const recognition = recognitionRef.current;
    if (recognition) {
      try {
        recognition.onresult = null;
        recognition.onerror = null;
        recognition.onend = null;
        recognition.abort();
      } catch {
        // ignore
      }
    }
    recognitionRef.current = null;
  }, []);

  const start = useCallback((language = 'en') => {
    if (!RecognitionClass) {
      setError('unsupported');
      return;
    }
    // Stop any previous session first.
    if (recognitionRef.current) {
      try {
        recognitionRef.current.abort();
      } catch {
        // ignore
      }
      recognitionRef.current = null;
    }

    setError(null);
    setInterim('');

    const recognition = new RecognitionClass();
    recognition.lang = getSpeechRecognitionLang(language);
    recognition.interimResults = true;
    recognition.continuous = false;
    recognition.maxAlternatives = 1;

    let finalText = '';

    recognition.onstart = () => {
      setListening(true);
    };

    recognition.onresult = (event) => {
      let interimText = '';
      let finalPart = '';
      for (let i = event.resultIndex; i < event.results.length; i += 1) {
        const result = event.results[i];
        const transcript = result[0]?.transcript || '';
        if (result.isFinal) {
          finalPart += transcript;
        } else {
          interimText += transcript;
        }
      }
      if (interimText) setInterim(interimText.trim());
      if (finalPart) {
        finalText = `${finalText} ${finalPart}`.trim();
        setInterim(finalText);
      }
    };

    recognition.onerror = (event) => {
      const code = event.error || 'generic';
      const known = [
        'not-allowed', 'service-not-allowed', 'no-speech', 'audio-capture', 'network',
      ];
      setError(known.includes(code) ? code : 'generic');
      setListening(false);
    };

    recognition.onend = () => {
      setListening(false);
      setInterim((current) => {
        const text = (finalText || current || '').trim();
        if (text) finalCallbackRef.current?.(text);
        return '';
      });
      if (recognitionRef.current === recognition) {
        recognitionRef.current = null;
      }
    };

    recognitionRef.current = recognition;
    try {
      recognition.start();
    } catch {
      setError('generic');
      setListening(false);
      recognitionRef.current = null;
    }
  }, [RecognitionClass]);

  return { supported, listening, interim, error, start, stop, clearError: () => setError(null) };
};
