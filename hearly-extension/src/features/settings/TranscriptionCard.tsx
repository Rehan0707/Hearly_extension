export function TranscriptionCard() {
  return (
    <section aria-labelledby="transcription-title">
      <p
        id="transcription-title"
        className="mb-2 px-0.5 text-[11px] font-semibold uppercase tracking-[0.14em] text-hearly-secondary"
      >
        Live Transcription Engine
      </p>
      <div className="rounded-xl border border-white/[0.07] bg-white/[0.025] px-3.5 py-4 shadow-[inset_0_1px_0_rgba(255,255,255,0.045)] transition-[background-color,border-color] duration-300 ease-out hover:border-white/[0.11] hover:bg-white/[0.04]">
        <div className="flex justify-between items-start mb-2">
          <div className="min-w-0 flex-1 pr-3">
            <p className="text-[13px] font-semibold leading-snug tracking-[-0.02em] text-white">
              Quantized Whisper-Tiny (Local)
            </p>
            <p className="mt-1 text-[11px] leading-snug tracking-[-0.01em] text-hearly-tertiary">
              100% on-device neural transcription running in WebAssembly. Zero audio leaves your browser.
            </p>
          </div>
          <span className="shrink-0 rounded-full border border-hearly-accent/25 bg-hearly-accent/[0.07] px-2 py-0.5 text-[10px] font-medium uppercase tracking-[0.1em] text-hearly-accent">
            On-Device Active
          </span>
        </div>

        <div className="mt-3 flex items-center gap-2 rounded-lg border border-white/5 bg-black/30 px-3 py-2 text-[11px] text-hearly-tertiary">
          <span className="h-1.5 w-1.5 rounded-full bg-hearly-accent animate-pulse" />
          <span>Multilingual support: English & Hindi (Marathi enabled)</span>
        </div>
      </div>
    </section>
  );
}
