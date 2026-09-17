import { STORAGE_KEYS } from '@/config/constants';
import type { AppSettings, VoiceProfile, TranscriptEntry } from '@/utils/types';
import { EncryptedLocalStorage } from './cryptoStorage';

// Guard: returns true only when running inside a real Chrome extension context.
// In normal browser (npm run dev), chrome.storage doesn't exist — we fall back to defaults.
const isChromeExtension = (): boolean =>
  typeof chrome !== 'undefined' && typeof chrome.storage !== 'undefined';

export async function loadVoiceProfile(): Promise<VoiceProfile | null> {
  if (!isChromeExtension()) return null;
  try {
    const profile = await EncryptedLocalStorage.decryptAndGet<VoiceProfile>(STORAGE_KEYS.voiceProfile);
    if (profile && typeof profile === 'object') {
      return {
        ...profile,
        embeddingModel: profile.embeddingModel ?? 'fallback',
        embedding:
          profile.embedding instanceof Float32Array
            ? profile.embedding
            : new Float32Array(profile.embedding),
      };
    }
  } catch (err) {
    logger.warn('[Hearly Storage] Encrypted profile load failed or unavailable in origin, falling back to runtime profile:', err);
  }

  try {
    const runtime = await loadRuntimeProfile();
    if (runtime && runtime.embedding) {
      return {
        id: runtime.id ?? 'runtime-profile',
        userName: runtime.userName ?? 'User',
        embedding: new Float32Array(runtime.embedding),
        embeddingModel: runtime.embeddingModel ?? 'fallback',
        enrolledAt: runtime.enrolledAt ?? Date.now(),
        isActive: true,
      };
    }
  } catch (err) {
    logger.error('[Hearly Storage] Runtime profile load failed:', err);
  }

  return null;
}

export async function saveVoiceProfile(profile: VoiceProfile): Promise<void> {
  if (!isChromeExtension()) return;
  await EncryptedLocalStorage.encryptAndSet(STORAGE_KEYS.voiceProfile, {
    ...profile,
    embedding: Array.from(profile.embedding),
  });
  // Also persist a lightweight runtime profile for quick access in the UI
  await chrome.storage.local.set({
    [STORAGE_KEYS.runtimeProfile]: {
      id: profile.id,
      userName: profile.userName,
      embedding: Array.from(profile.embedding),
      embeddingModel: profile.embeddingModel,
      enrolledAt: profile.enrolledAt,
    },
  });
}

export async function loadRuntimeProfile(): Promise<Partial<VoiceProfile> | null> {
  if (!isChromeExtension()) return null;
  return new Promise((resolve) => {
    chrome.storage.local.get([STORAGE_KEYS.runtimeProfile], (result) => {
      const p = result[STORAGE_KEYS.runtimeProfile];
      resolve(p ?? null);
    });
  });
}

export async function saveRuntimeProfile(profile: Partial<VoiceProfile>): Promise<void> {
  if (!isChromeExtension()) return;
  return new Promise((resolve) => {
    chrome.storage.local.set({ [STORAGE_KEYS.runtimeProfile]: profile }, resolve);
  });
}

export async function loadAppSettings(): Promise<Partial<AppSettings>> {
  if (!isChromeExtension()) return {};
  const raw = await chrome.storage.local.get(STORAGE_KEYS.appSettings);
  const v = raw[STORAGE_KEYS.appSettings];
  return v && typeof v === 'object' ? (v as AppSettings) : {};
}

export async function saveAppSettings(settings: AppSettings): Promise<void> {
  if (!isChromeExtension()) return;
  await chrome.storage.local.set({ [STORAGE_KEYS.appSettings]: settings });
}

export async function saveEnrollmentState(data: {
  isEnrolled: boolean
  userName: string
}): Promise<void> {
  if (!isChromeExtension()) return;
  return new Promise((resolve) => {
    chrome.storage.local.set({ hearly_enrollment: data }, resolve)
  })
}

export async function loadEnrollmentState(): Promise<{
  isEnrolled: boolean
  userName: string
} | null> {
  if (!isChromeExtension()) return null;
  return new Promise((resolve) => {
    chrome.storage.local.get('hearly_enrollment', (result) => {
      const data = result.hearly_enrollment as { isEnrolled: boolean; userName: string } | undefined
      resolve(data ?? null)
    })
  })
}

export async function clearEnrollmentState(): Promise<void> {
  if (!isChromeExtension()) return;
  return new Promise((resolve) => {
    chrome.storage.local.remove(
      [
        'hearly_enrollment',
        'hearly_filter',
        'hearly_transcript',
        STORAGE_KEYS.voiceProfile,
        STORAGE_KEYS.runtimeProfile,
        'hearly_app_settings',
        'hearly_transcript_meta',
        'hearly_transcript_entries'
      ],
      resolve
    )
  })
}

// Filter state
export async function saveFilterState(isActive: boolean): Promise<void> {
  if (!isChromeExtension()) return;
  return new Promise((resolve) => {
    chrome.storage.local.set({ hearly_filter: { isActive } }, resolve)
  })
}

export async function loadFilterState(): Promise<{ isActive: boolean }> {
  if (!isChromeExtension()) return { isActive: true };
  return new Promise((resolve) => {
    chrome.storage.local.get('hearly_filter', (result) => {
      resolve((result.hearly_filter as { isActive: boolean } | undefined) ?? { isActive: true })
    })
  })
}

// Transcript state
export async function saveTranscriptState(isEnabled: boolean): Promise<void> {
  if (!isChromeExtension()) return;
  return new Promise((resolve) => {
    chrome.storage.local.set({ hearly_transcript: { isEnabled } }, resolve)
  })
}

export async function loadTranscriptState(): Promise<{ isEnabled: boolean }> {
  if (!isChromeExtension()) return { isEnabled: true };
  return new Promise((resolve) => {
    chrome.storage.local.get('hearly_transcript', (result) => {
      resolve((result.hearly_transcript as { isEnabled: boolean } | undefined) ?? { isEnabled: true })
    })
  })
}

export async function loadTranscriptEntries(): Promise<TranscriptEntry[]> {
  if (!isChromeExtension()) return [];
  const entries = await EncryptedLocalStorage.decryptAndGet<TranscriptEntry[]>('hearly_transcript_entries');
  return entries ?? [];
}

export async function saveTranscriptEntries(entries: TranscriptEntry[]): Promise<void> {
  if (!isChromeExtension()) return;
  await EncryptedLocalStorage.encryptAndSet('hearly_transcript_entries', entries);
}

export type SubscriptionState = {
  isPro: boolean;
  planName: string;
  paymentId?: string;
  paidAt?: number;
};

export async function saveSubscriptionState(sub: SubscriptionState): Promise<void> {
  if (!isChromeExtension()) return;
  return new Promise((resolve) => {
    chrome.storage.local.set({ hearly_subscription: sub }, resolve);
  });
}

export async function loadSubscriptionState(): Promise<SubscriptionState | null> {
  if (!isChromeExtension()) return null;
  return new Promise((resolve) => {
    chrome.storage.local.get('hearly_subscription', (result) => {
      resolve((result.hearly_subscription as SubscriptionState | undefined) ?? null);
    });
  });
}
