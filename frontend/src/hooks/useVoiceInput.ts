import { useState, useRef, useCallback } from 'react';

// Web Speech API types not always included in lib.dom.d.ts
interface SpeechRecognitionEvent extends Event {
  results: SpeechRecognitionResultList;
  resultIndex: number;
}
interface SpeechRecognitionResultList {
  readonly length: number;
  [index: number]: SpeechRecognitionResult;
}
interface SpeechRecognitionResult {
  readonly length: number;
  readonly isFinal: boolean;
  [index: number]: SpeechRecognitionAlternative;
}
interface SpeechRecognitionAlternative {
  readonly transcript: string;
  readonly confidence: number;
}
interface SpeechRecognitionInstance extends EventTarget {
  lang: string;
  continuous: boolean;
  interimResults: boolean;
  start(): void;
  stop(): void;
  onresult: ((e: SpeechRecognitionEvent) => void) | null;
  onerror: (() => void) | null;
  onend: (() => void) | null;
}
interface SpeechRecognitionConstructor {
  new(): SpeechRecognitionInstance;
}

declare global {
  interface Window {
    SpeechRecognition?: SpeechRecognitionConstructor;
    webkitSpeechRecognition?: SpeechRecognitionConstructor;
  }
}

interface UseVoiceInputReturn {
  isRecording: boolean;
  isSupported: boolean;
  toggle: (onResult: (text: string) => void, onInterim?: (text: string) => void) => void;
  cancel: () => void;
}

export function useVoiceInput(): UseVoiceInputReturn {
  const [isRecording, setIsRecording] = useState(false);
  const recogRef   = useRef<SpeechRecognitionInstance | null>(null);
  const recordingRef = useRef(false); // avoids stale closure in toggle
  const cancelledRef = useRef(false); // suppress onend fallback on explicit cancel

  const SR = typeof window !== 'undefined'
    ? (window.SpeechRecognition ?? window.webkitSpeechRecognition)
    : undefined;

  const isSecure = typeof window !== 'undefined' &&
    (window.location.protocol === 'https:' ||
     window.location.hostname === 'localhost' ||
     window.location.hostname === '127.0.0.1');

  const isSupported = !!SR && isSecure;

  const toggle = useCallback((
    onResult: (text: string) => void,
    onInterim?: (text: string) => void,
  ) => {
    if (!SR) return;

    if (recordingRef.current) {
      recogRef.current?.stop();
      return;
    }

    const recognition = new SR();
    recognition.lang = 'en-US';
    recognition.continuous = false;
    recognition.interimResults = !!onInterim;

    let lastTranscript = '';
    let finalDelivered = false;
    cancelledRef.current = false;

    recognition.onresult = (e: SpeechRecognitionEvent) => {
      let interimText = '';
      let finalText = '';
      // Always scan from 0 — with continuous:false there is at most one result group
      for (let i = 0; i < e.results.length; i++) {
        const r = e.results[i];
        const text = r[0]?.transcript ?? '';
        if (r.isFinal) finalText += text;
        else interimText += text;
      }
      if (interimText) {
        lastTranscript = interimText;
        if (onInterim) onInterim(interimText);
      }
      if (finalText) {
        lastTranscript = finalText;
        finalDelivered = true;
        onResult(finalText);
      }
    };

    recognition.onerror = () => {
      recordingRef.current = false;
      setIsRecording(false);
    };

    recognition.onend = () => {
      // Fallback: isFinal may never fire in some browsers/network conditions
      if (!cancelledRef.current && !finalDelivered && lastTranscript) {
        onResult(lastTranscript);
      }
      cancelledRef.current = false;
      recordingRef.current = false;
      setIsRecording(false);
    };

    recognition.start();
    recogRef.current = recognition;
    recordingRef.current = true;
    setIsRecording(true);
  }, [SR]);

  // Stop recording and discard any captured speech
  const cancel = useCallback(() => {
    if (!recordingRef.current) return;
    cancelledRef.current = true;
    recogRef.current?.stop();
  }, []);

  return { isRecording, isSupported, toggle, cancel };
}
