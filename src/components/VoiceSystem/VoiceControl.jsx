import React from 'react';
import './VoiceControl.css';

const STATE_LABEL_KEYS = {
  idle: 'stateIdle',
  thinking: 'stateThinking',
  pointing_error: 'statePointing',
  explaining: 'stateExplaining',
  success: 'stateSuccess',
};

/**
 * Compact, professional avatar controls:
 * microphone (STT), stop / replay / mute (TTS), FR/EN voice selector and
 * behavioural state indicator.
 */
const VoiceControl = ({
  t,
  language,
  onLanguageChange,
  avatarState = 'idle',
  isSpeaking = false,
  muted = false,
  onToggleMute,
  onStop,
  onReplay,
  canReplay = false,
  ttsSupported = true,
  voiceName = '',
  sttSupported = true,
  listening = false,
  interim = '',
  sttError = null,
  onToggleMic,
}) => {
  const stateLabel = t[STATE_LABEL_KEYS[avatarState] || 'stateIdle'];
  const showMicStatus = listening || interim;

  return (
    <div className="voice-control-panel">
      <div className="behavior-row">
        <div
          className={`behavior-state state-${avatarState}`}
          data-testid="behavior-state"
          data-state={avatarState}
        >
          <span className="state-dot" />
          <span className="state-label">{stateLabel}</span>
          {isSpeaking && (
            <span className="speaking-bars" aria-hidden="true">
              <span />
              <span />
              <span />
              <span />
            </span>
          )}
        </div>

        <div className="language-switch" role="group" aria-label={t.voiceLabel}>
          <button
            type="button"
            className={language === 'fr' ? 'active' : ''}
            onClick={() => onLanguageChange('fr')}
            aria-pressed={language === 'fr'}
            title="Français"
          >
            FR
          </button>
          <button
            type="button"
            className={language === 'en' ? 'active' : ''}
            onClick={() => onLanguageChange('en')}
            aria-pressed={language === 'en'}
            title="English"
          >
            EN
          </button>
        </div>
      </div>

      <div className="voice-buttons">
        <button
          type="button"
          className={`voice-btn mic-btn ${listening ? 'listening' : ''}`}
          onClick={onToggleMic}
          disabled={!sttSupported}
          title={sttSupported ? (listening ? t.micStop : t.micStart) : t.micUnsupported}
          data-testid="mic-button"
        >
          <span className="voice-btn-icon">{listening ? '⏺' : '🎙'}</span>
          <span>{listening ? t.stopVoice : t.mic}</span>
        </button>

        <button
          type="button"
          className="voice-btn"
          onClick={onStop}
          disabled={!isSpeaking}
          title={t.stopVoice}
          data-testid="stop-button"
        >
          <span className="voice-btn-icon">⏹</span>
          <span>{t.stopVoice}</span>
        </button>

        <button
          type="button"
          className="voice-btn"
          onClick={onReplay}
          disabled={!canReplay}
          title={t.replayVoice}
          data-testid="replay-button"
        >
          <span className="voice-btn-icon">↻</span>
          <span>{t.replayVoice}</span>
        </button>

        <button
          type="button"
          className={`voice-btn ${muted ? 'muted' : ''}`}
          onClick={onToggleMute}
          title={muted ? t.unmute : t.mute}
          data-testid="mute-button"
          aria-pressed={muted}
        >
          <span className="voice-btn-icon">{muted ? '🔇' : '🔊'}</span>
          <span>{muted ? t.unmute : t.mute}</span>
        </button>
      </div>

      {showMicStatus && (
        <div className="mic-status" role="status">
          <span className="mic-dot" />
          <span>{t.listening}…</span>
          {interim && <span className="mic-interim">“{interim}”</span>}
        </div>
      )}

      {sttError && (
        <div className="voice-note error" role="alert">
          {t.sttErrors?.[sttError] || t.sttErrors?.generic}
        </div>
      )}
      {!sttSupported && <div className="voice-note">{t.micUnsupported}</div>}
      {!ttsSupported && <div className="voice-note error">{t.ttsUnsupported}</div>}
      {ttsSupported && voiceName && (
        <div className="voice-note voice-name" title={voiceName}>
          {t.voiceLabel} : {voiceName}
        </div>
      )}
    </div>
  );
};

export default VoiceControl;
