import { pipeline, env, type AutomaticSpeechRecognitionPipeline } from '@xenova/transformers';
import { logger } from '@/utils/logger';

export type LocalSttResult = {
  text: string;
  score: number;
  unavailable: boolean;
};

const TARGET_SAMPLE_RATE = 16_000;
const MANIFEST_URL = 'http://localhost:8787/api/models/manifest';
const DEFAULT_MODEL_NAME = 'Xenova/whisper-tiny.en';

// Configure transformers.js for Chrome extension & browser caching
env.allowLocalModels = false;
env.useBrowserCache = true; // Persists model assets in the browser Cache API
if (env.backends?.onnx?.wasm) {
  env.backends.onnx.wasm.numThreads = 1;
}

let transcriberPromise: Promise<AutomaticSpeechRecognitionPipeline | null> | null = null;

function resampleLinear(
  samples: Float32Array,
  sourceSampleRate: number,
  targetSampleRate: number,
): Float32Array {
  if (sourceSampleRate === targetSampleRate) return samples;
  const targetLength = Math.max(1, Math.round((samples.length * targetSampleRate) / sourceSampleRate));
  const output = new Float32Array(targetLength);
  const ratio = sourceSampleRate / targetSampleRate;
  for (let i = 0; i < targetLength; i += 1) {
    const sourceIndex = i * ratio;
    const left = Math.floor(sourceIndex);
    const right = Math.min(samples.length - 1, left + 1);
    const weight = sourceIndex - left;
    output[i] = (samples[left] ?? 0) * (1 - weight) + (samples[right] ?? 0) * weight;
  }
  return output;
}

async function getTranscriber(): Promise<AutomaticSpeechRecognitionPipeline | null> {
  if (!transcriberPromise) {
    transcriberPromise = (async () => {
      try {
        let modelName = DEFAULT_MODEL_NAME;
        try {
          const manifestRes = await fetch(MANIFEST_URL).catch(() => null);
          if (manifestRes && manifestRes.ok) {
            const manifest = await manifestRes.json();
            if (manifest?.models?.stt?.model_id) {
              modelName = manifest.models.stt.model_id;
            }
          }
        } catch {
          // Use default model name
        }

        logger.info(`[Hearly] Initializing local Whisper pipeline (${modelName}, quantized INT8)...`);
        const asr = await pipeline('automatic-speech-recognition', modelName, {
          quantized: true,
        });
        logger.info(`[Hearly] Whisper model loaded: ${modelName}`);
        return asr as unknown as AutomaticSpeechRecognitionPipeline;
      } catch (error) {
        logger.warn('[Hearly] Local Whisper STT model loading failed:', error);
        return null;
      }
    })();
  }
  return transcriberPromise;
}

/**
 * Transcribe 16kHz mono PCM samples locally using English Whisper-tiny (whisper-tiny.en).
 * Zero cloud dependency — 100% on-device AI transcription.
 */
export async function transcribePcmWithOnnx(
  samples: Float32Array,
  sampleRate: number,
  language = 'en',
): Promise<LocalSttResult> {
  const transcriber = await getTranscriber();
  if (!transcriber) {
    return { text: '', score: 0, unavailable: true };
  }

  try {
    const pcm16k = resampleLinear(samples, sampleRate, TARGET_SAMPLE_RATE);

    const output = await transcriber(pcm16k, {
      language: language === 'en' ? 'english' : 'english',
      task: 'transcribe',
      chunk_length_s: 30,
    });

    let recognizedText = '';
    if (typeof output === 'object' && output !== null && 'text' in output) {
      recognizedText = String((output as { text: string }).text || '').trim();
    } else if (Array.isArray(output) && output.length > 0 && typeof output[0] === 'object' && output[0] !== null && 'text' in output[0]) {
      recognizedText = String((output[0] as { text: string }).text || '').trim();
    }

    return {
      text: recognizedText,
      score: recognizedText ? 1.0 : 0.0,
      unavailable: false,
    };
  } catch (error) {
    logger.warn('[Hearly] Local Whisper inference error:', error);
    return { text: '', score: 0, unavailable: true };
  }
}
