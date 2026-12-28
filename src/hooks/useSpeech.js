import { useCallback, useEffect, useRef, useState } from 'react';

const SPEECH_LOCALES = {
  fr: ['fr-FR', 'fr-CA', 'fr-BE', 'fr-CH'],
  en: ['en-US', 'en-GB', 'en-AU', 'en-CA', 'en-IE'],
};

const FR_HINTS = new Set([
  'le', 'la', 'les', 'un', 'une', 'des', 'de', 'du', 'et', 'est', 'ce', 'cette',
  'que', 'qui', 'pourquoi', 'comment', 'dans', 'avec', 'pour', 'pas', 'ton', 'ta',
  'mon', 'ma', 'mes', 'erreur', 'code', 'ligne', 'corriger', 'fonction', 'liste',
  'valeur', 'resultat', 'résultat', 'indice', 'doit', 'peux', 'faut', 'tous', 'les',
  'tests', 'passent', 'travail', 'excellent', 'analyse', 'problème', 'probleme',
]);
const EN_HINTS = new Set([
  'the', 'a', 'an', 'and', 'or', 'is', 'are', 'to', 'of', 'in', 'on', 'for', 'with',
  'this', 'that', 'it', 'you', 'your', 'what', 'why', 'how', 'does', 'do', 'not',
  'can', 'should', 'code', 'error', 'function', 'fix', 'correction', 'explain',
  'problem', 'line', 'list', 'index', 'value', 'result', 'because', 'tests', 'pass',
  'job', 'great', 'work', 'analysis', 'try', 'again', 'found', 'issue',
]);

const stripMarkdownForSpeech = (raw) => {
  if (!raw) return '';
  return raw
    .replace(/\r\n/g, '\n')
    .replace(/```[\s\S]*?```/g, ' ')
    .replace(/`([^`]*)`/g, ' $1 ')
    .replace(/\[([^\]]+)\]\([^)]+\)/g, '$1')
    .replace(/\[\s*(?:source|doc|documentation)\s*\d+\s*\]/gi, ' ')
    .replace(/\(\s*(?:source|doc|documentation)\s*\d+\s*\)/gi, ' ')
    .replace(/^\s{0,3}#{1,6}\s*/gm, ' ')
    .replace(/[*_~]{1,3}/g, ' ')
    .replace(/^\s*[-*+]\s+/gm, ' ')
    .replace(/\s+/g, ' ')
    .trim();
};

const detectTextLanguage = (text, fallback = 'en') => {
  if (!text) return fallback;
  if (/[àâäçéèêëîïôöùûüÿœæ]/i.test(text)) return 'fr';
  const normalized = text
    .toLowerCase()
    .normalize('NFD')
    .replace(/[\u0300-\u036f]/g, '');
  const words = normalized.match(/[a-z']+/g) || [];
  let frScore = 0;
  let enScore = 0;
  for (const word of words) {
    if (FR_HINTS.has(word)) frScore += 1;
    if (EN_HINTS.has(word)) enScore += 1;
  }
  if (frScore > enScore) return 'fr';
  if (enScore > frScore) return 'en';
  return fallback;
};

const scoreVoice = (voice, lang) => {
  const locales = SPEECH_LOCALES[lang] || SPEECH_LOCALES.en;
  const voiceLang = (voice.lang || '').replace('_', '-').toLowerCase();
  const prefix = lang === 'fr' ? 'fr' : 'en';
  if (!voiceLang.startsWith(prefix)) return -1;

  let score = 0;
  const localeIndex = locales.findIndex((locale) => locale.toLowerCase() === voiceLang);
  if (localeIndex >= 0) {
    score += 100 - localeIndex * 4;
  } else {
    score += 40;
  }

  const name = (voice.name || '').toLowerCase();
  if (name.includes('natural') || name.includes('neural')) score += 18;
  if (name.includes('google')) score += 14;
  if (name.includes('microsoft')) score += 10;
  if (voice.localService) score += 8;
  if (name.includes('espeak')) score -= 20;
  return score;
};

export const pickVoiceForLanguage = (voices, lang) => {
  const candidates = (voices || []).filter((voice) => scoreVoice(voice, lang) >= 0);
  if (!candidates.length) return null;
  return candidates
    .slice()
    .sort((a, b) => scoreVoice(b, lang) - scoreVoice(a, lang))[0];
};

const splitLongSentence = (sentence, maxLen) => {
  if (sentence.length <= maxLen) return [sentence];
  const parts = [];
  let remaining = sentence.trim();
  while (remaining.length > maxLen) {
    let cut = remaining.lastIndexOf(' ', maxLen);
    if (cut < maxLen * 0.45) cut = maxLen;
    parts.push(remaining.slice(0, cut).trim());
    remaining = remaining.slice(cut).trim();
  }
  if (remaining) parts.push(remaining);
  return parts;
};

const splitIntoChunks = (text, maxLen = 170) => {
  const sentenceMatches = text.match(/[^.!?]+[.!?]+(?:\s+|$)|[^.!?]+$/g) || [text];
  const sentences = sentenceMatches
    .flatMap((sentence) => splitLongSentence(sentence.trim(), maxLen))
    .filter(Boolean);

  const chunks = [];
  let current = '';
  for (const sentence of sentences) {
    if (!current) {
      current = sentence;
    } else if (`${current} ${sentence}`.length <= maxLen) {
      current = `${current} ${sentence}`;
    } else {
      chunks.push(current);
      current = sentence;
    }
  }
  if (current) chunks.push(current);
  return chunks.length ? chunks : [text];
};

/**
 * Reliable Web Speech API controller:
 * - always cancels any previous utterance;
 * - waits for asynchronous voice loading;
 * - strictly selects a voice matching the text language;
 * - chunks long text to avoid Chrome's ~15s cutoff;
 * - reports real playback state through onstart / onboundary / onend.
 */
export const useSpeech = ({ uiLanguage = 'en', activityRef } = {}) => {
  const [supported] = useState(
    () => typeof window !== 'undefined' && 'speechSynthesis' in window
  );
  const [voices, setVoices] = useState([]);
  const [speaking, setSpeaking] = useState(false);
  const [muted, setMuted] = useState(() => {
    try {
      return window.localStorage.getItem('mentor-muted') === '1';
    } catch {
      return false;
    }
  });
  const [hasSpeech, setHasSpeech] = useState(false);
  const [activeVoiceName, setActiveVoiceName] = useState('');
  const [activeLanguage, setActiveLanguage] = useState(uiLanguage);

  const voicesRef = useRef([]);
  const mutedRef = useRef(muted);
  const runIdRef = useRef(0);
  const timersRef = useRef([]);
  const keepAliveRef = useRef(null);
  const lastTextRef = useRef('');
  const lastLangRef = useRef(uiLanguage);
  const fallbackActivityRef = useRef({ speaking: false, boundaryTick: 0 });
  const activity = activityRef || fallbackActivityRef;
  const uiLanguageRef = useRef(uiLanguage);

  useEffect(() => {
    uiLanguageRef.current = uiLanguage;
  }, [uiLanguage]);

  useEffect(() => {
    mutedRef.current = muted;
    try {
      window.localStorage.setItem('mentor-muted', muted ? '1' : '0');
    } catch {
      // ignore storage failures
    }
  }, [muted]);

  const clearTimers = useCallback(() => {
    timersRef.current.forEach((timer) => clearTimeout(timer));
    timersRef.current = [];
    if (keepAliveRef.current) {
      clearInterval(keepAliveRef.current);
      keepAliveRef.current = null;
    }
  }, []);

  useEffect(() => {
    if (!supported) return undefined;
    let pollTimer = null;

    const loadVoices = () => {
      const loaded = window.speechSynthesis.getVoices();
      if (loaded && loaded.length > 0) {
        voicesRef.current = loaded;
        setVoices(loaded);
        if (pollTimer) {
          clearInterval(pollTimer);
          pollTimer = null;
        }
      }
    };

    loadVoices();
    window.speechSynthesis.addEventListener?.('voiceschanged', loadVoices);
    // Safari / older Chromium sometimes only expose voices after a delay.
    window.speechSynthesis.onvoiceschanged = loadVoices;
    pollTimer = setInterval(loadVoices, 400);
    const stopPolling = setTimeout(() => {
      if (pollTimer) {
        clearInterval(pollTimer);
        pollTimer = null;
      }
    }, 6000);

    return () => {
      window.speechSynthesis.removeEventListener?.('voiceschanged', loadVoices);
      if (pollTimer) clearInterval(pollTimer);
      clearTimeout(stopPolling);
    };
  }, [supported]);

  const resetPlaybackActivity = useCallback(() => {
    activity.current.speaking = false;
    if (!activityRef) {
      fallbackActivityRef.current.speaking = false;
    }
  }, [activity, activityRef]);

  const stop = useCallback(() => {
    runIdRef.current += 1;
    clearTimers();
    if (supported) {
      window.speechSynthesis.cancel();
      if (window.speechSynthesis.paused) {
        window.speechSynthesis.resume();
      }
    }
    resetPlaybackActivity();
    setSpeaking(false);
  }, [clearTimers, resetPlaybackActivity, supported]);

  useEffect(() => () => {
    runIdRef.current += 1;
    clearTimers();
    if (supported) window.speechSynthesis.cancel();
    activity.current.speaking = false;
  }, [activity, clearTimers, supported]);

  const speak = useCallback((rawText, options = {}) => {
    if (!supported) return;
    const text = stripMarkdownForSpeech(rawText);
    if (!text) return;
    if (mutedRef.current) {
      lastTextRef.current = text;
      lastLangRef.current = options.language || uiLanguageRef.current;
      setHasSpeech(true);
      return;
    }

    const fallbackLang = options.language || uiLanguageRef.current || 'en';
    const lang = detectTextLanguage(text, fallbackLang === 'fr' ? 'fr' : 'en');
    const locale = (SPEECH_LOCALES[lang] || SPEECH_LOCALES.en)[0];

    // Always cancel any previous speech before starting a new one.
    runIdRef.current += 1;
    const runId = runIdRef.current;
    clearTimers();
    window.speechSynthesis.cancel();
    if (window.speechSynthesis.paused) {
      window.speechSynthesis.resume();
    }
    resetPlaybackActivity();
    setSpeaking(false);

    lastTextRef.current = text;
    lastLangRef.current = lang;
    setHasSpeech(true);
    setActiveLanguage(lang);

    const availableVoices = voicesRef.current.length
      ? voicesRef.current
      : window.speechSynthesis.getVoices();
    const voice = pickVoiceForLanguage(availableVoices, lang);
    // Never attach a voice from another language. If no matching voice is
    // available we rely on utterance.lang so the browser selects a matching one.
    setActiveVoiceName(voice ? `${voice.name} (${voice.lang})` : locale);

    const chunks = splitIntoChunks(text, 170);
    let boundaryEvents = 0;

    const finish = () => {
      if (runId !== runIdRef.current) return;
      clearTimers();
      resetPlaybackActivity();
      setSpeaking(false);
    };

    const speakChunk = (index) => {
      if (runId !== runIdRef.current) return;
      if (index >= chunks.length) {
        finish();
        return;
      }

      const chunk = chunks[index];
      const utterance = new window.SpeechSynthesisUtterance(chunk);
      utterance.lang = voice ? voice.lang : locale;
      if (voice) utterance.voice = voice;
      utterance.rate = 1.0;
      utterance.pitch = 1.0;
      utterance.volume = 1.0;

      utterance.onstart = () => {
        if (runId !== runIdRef.current) return;
        activity.current.speaking = true;
        setSpeaking(true);
      };

      utterance.onboundary = (event) => {
        if (runId !== runIdRef.current) return;
        const name = event.name || 'word';
        if (name === 'word' || name === 'sentence' || name === 'clause') {
          boundaryEvents += 1;
          activity.current.boundaryTick += 1;
        }
      };

      utterance.onend = () => {
        if (runId !== runIdRef.current) return;
        if (index >= chunks.length - 1) {
          finish();
        } else {
          // Keep the speaking state during the tiny inter-chunk gap.
          const gapTimer = setTimeout(() => speakChunk(index + 1), 70);
          timersRef.current.push(gapTimer);
        }
      };

      utterance.onerror = (event) => {
        if (runId !== runIdRef.current) return;
        if (event.error === 'interrupted' || event.error === 'canceled') return;
        if (event.error === 'not-allowed') {
          // Browsers may block speech without prior user gesture.
          setActiveVoiceName(uiLanguageRef.current === 'fr'
            ? 'Audio bloqué par le navigateur'
            : 'Audio blocked by browser');
        }
        finish();
      };

      try {
        window.speechSynthesis.resume();
        window.speechSynthesis.speak(utterance);
      } catch {
        finish();
      }
    };

    // Small delay after cancel() avoids a known Chromium race condition.
    const startTimer = setTimeout(() => speakChunk(0), 90);
    timersRef.current.push(startTimer);

    // Safety net: some Chromium builds pause long utterances silently.
    keepAliveRef.current = setInterval(() => {
      if (runId !== runIdRef.current) return;
      if (window.speechSynthesis.speaking && !window.speechSynthesis.paused) {
        // resume() is a no-op while speaking; calling it resets idle timers.
        window.speechSynthesis.resume();
      }
    }, 8000);
  }, [clearTimers, resetPlaybackActivity, supported]);

  const replay = useCallback(() => {
    if (!lastTextRef.current) return;
    const wasMuted = mutedRef.current;
    mutedRef.current = false;
    speak(lastTextRef.current, { language: lastLangRef.current || uiLanguageRef.current });
    mutedRef.current = wasMuted;
  }, [speak]);

  const toggleMute = useCallback(() => {
    const next = !mutedRef.current;
    mutedRef.current = next;
    setMuted(next);
    if (next) {
      stop();
    }
  }, [stop]);

  return {
    supported,
    voices,
    speaking,
    muted,
    toggleMute,
    stop,
    replay,
    speak,
    hasSpeech,
    activeVoiceName,
    activeLanguage,
    detectLanguage: (text) => detectTextLanguage(text, uiLanguageRef.current),
  };
};
