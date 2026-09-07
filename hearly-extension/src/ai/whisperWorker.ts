/**
 * Whisper STT worker entry — instantiated from background/worker bundle.
 */
export type WhisperWorkerRequest = {
  audio: Float32Array;
  language: 'en';
};

export type WhisperWorkerResponse = { text: string; confidence: number };
