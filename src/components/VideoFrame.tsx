import { useState, useEffect, useRef, useCallback } from "react";
import { Play, Pause, AlertCircle } from "lucide-react";
import { type LessonSegment } from "@/lib/api";
import { decodeAndConcatenateSegments } from "@/lib/audio";

interface VideoFrameProps {
  lesson?: {
    id: number;
    title: string;
    topic: string;
    segments: LessonSegment[];
  } | null;
  onNarrationChange?: (narration: string | null) => void;
  onLessonComplete?: (topic: string) => void;
}

const VideoFrame = ({ lesson, onNarrationChange, onLessonComplete }: VideoFrameProps) => {
  const [currentIndex, setCurrentIndex] = useState(0);
  const [isPlaying, setIsPlaying] = useState(false);
  const [isReady, setIsReady] = useState(false);
  const [loadError, setLoadError] = useState<string | null>(null);

  const contextRef = useRef<AudioContext | null>(null);
  const concatenatedRef = useRef<AudioBuffer | null>(null);
  const segmentStartTimesRef = useRef<number[]>([]);
  const totalDurationRef = useRef<number>(0);
  const sourceNodeRef = useRef<AudioBufferSourceNode | null>(null);
  const playbackStartTimeRef = useRef<number>(0);
  const startOffsetRef = useRef<number>(0);
  const syncRafRef = useRef<number>(0);
  const lessonCompletedRef = useRef<boolean>(false);
  const intentionalStopRef = useRef<boolean>(false);
  const hasAutoPlayedRef = useRef<boolean>(false);
  const onLessonCompleteRef = useRef(onLessonComplete);

  const lessonRef = useRef(lesson);
  lessonRef.current = lesson;
  const narrationRef = useRef(onNarrationChange);
  narrationRef.current = onNarrationChange;
  onLessonCompleteRef.current = onLessonComplete;

  // ── Decode and concatenate all segment audio when lesson loads ─────
  useEffect(() => {
    if (!lesson?.segments?.length) {
      setIsReady(false);
      setLoadError(null);
      concatenatedRef.current = null;
      segmentStartTimesRef.current = [];
      totalDurationRef.current = 0;
      contextRef.current = null;
      setCurrentIndex(0);
      setIsPlaying(false);
      narrationRef.current?.(null);
      return;
    }

    setLoadError(null);
    setIsReady(false);
    const segments = lesson.segments;
    const base64List = segments.map((s) => s.audioBase64 || "").filter(Boolean);

    if (base64List.length === 0) {
      setLoadError("No audio in segments");
      return;
    }

    const ctx = contextRef.current ?? new AudioContext();
    if (!contextRef.current) contextRef.current = ctx;

    // Reset lesson completed flag and auto-play flag for new lesson
    lessonCompletedRef.current = false;
    hasAutoPlayedRef.current = false;

    decodeAndConcatenateSegments(ctx, base64List)
      .then(({ buffer, segmentStartTimes }) => {
        concatenatedRef.current = buffer;
        segmentStartTimesRef.current = segmentStartTimes;
        totalDurationRef.current = buffer.duration;
        setIsReady(true);
        setCurrentIndex(0);
        startOffsetRef.current = 0;
        narrationRef.current?.(segments[0]?.narration ?? null);
      })
      .catch((err) => {
        console.error("Failed to decode/concatenate segment audio:", err);
        setLoadError(err instanceof Error ? err.message : "Failed to load audio");
      });
  }, [lesson]);

  // ── Sync loop: update current segment index from playback position ──
  const syncSegmentFromTime = useCallback((currentTime: number) => {
    const segments = lessonRef.current?.segments;
    const starts = segmentStartTimesRef.current;
    if (!segments?.length || !starts.length) return;

    let index = 0;
    for (let i = 0; i < starts.length; i++) {
      const nextStart = i + 1 < starts.length ? starts[i + 1] : totalDurationRef.current;
      if (currentTime >= starts[i] && currentTime < nextStart) {
        index = i;
        break;
      }
      if (currentTime < starts[i]) break;
      index = i;
    }
    setCurrentIndex(index);
    narrationRef.current?.(segments[index]?.narration ?? null);
  }, []);

  const isPlayingRef = useRef(isPlaying);
  isPlayingRef.current = isPlaying;

  const runSyncLoopStable = useCallback(() => {
    const ctx = contextRef.current;
    const segments = lessonRef.current?.segments;
    if (!ctx || !concatenatedRef.current) return;

    const currentTime = Math.min(
      startOffsetRef.current + (ctx.currentTime - playbackStartTimeRef.current),
      totalDurationRef.current
    );

    // Reached end: stop source, update state, stop sync loop
    if (currentTime >= totalDurationRef.current - 0.05) {
      const src = sourceNodeRef.current;
      if (src) {
        try {
          src.stop();
          src.disconnect();
        } catch {
          // already stopped
        }
        sourceNodeRef.current = null;
      }
      setIsPlaying(false);
      startOffsetRef.current = 0;
      cancelAnimationFrame(syncRafRef.current);
      setCurrentIndex(0);
      if (segments?.length) narrationRef.current?.(segments[0]?.narration ?? null);
      return;
    }

    syncSegmentFromTime(currentTime);

    if (isPlayingRef.current) {
      syncRafRef.current = requestAnimationFrame(runSyncLoopStable);
    }
  }, [syncSegmentFromTime]);

  // ── Play: start single concatenated buffer from startOffsetRef ──────
  const play = useCallback(() => {
    const ctx = contextRef.current;
    const buffer = concatenatedRef.current;
    const segments = lessonRef.current?.segments;
    if (!ctx || !buffer || !segments?.length) return;

    // Stop any existing source so we never have two playing
    const existing = sourceNodeRef.current;
    if (existing) {
      try {
        existing.stop();
        existing.disconnect();
      } catch {
        // already stopped
      }
      sourceNodeRef.current = null;
    }

    // Resume context if suspended (e.g. after user gesture)
    if (ctx.state === "suspended") {
      ctx.resume();
    }

    const source = ctx.createBufferSource();
    source.buffer = buffer;
    source.connect(ctx.destination);
    source.onended = () => {
      if (sourceNodeRef.current === source) {
        sourceNodeRef.current = null;
      }
      try {
        source.disconnect();
      } catch {
        // ignore
      }
      setIsPlaying(false);
      cancelAnimationFrame(syncRafRef.current);
      
      // Check if this was a natural completion (not intentional stop/pause)
      const wasIntentionalStop = intentionalStopRef.current;
      intentionalStopRef.current = false; // Reset flag
      
      if (!wasIntentionalStop && !lessonCompletedRef.current) {
        // Natural completion - call onLessonComplete and reset for next play
        lessonCompletedRef.current = true;
        const topic = lessonRef.current?.topic;
        if (topic && onLessonCompleteRef.current) {
          onLessonCompleteRef.current(topic);
        }
        startOffsetRef.current = 0;
        setCurrentIndex(0);
        narrationRef.current?.(segments[0]?.narration ?? null);
      }
      // When pause: do NOT reset startOffsetRef/currentIndex - preserve position
    };

    source.start(0, startOffsetRef.current);
    sourceNodeRef.current = source;
    playbackStartTimeRef.current = ctx.currentTime;
    setIsPlaying(true);
    syncSegmentFromTime(startOffsetRef.current);
    syncRafRef.current = requestAnimationFrame(runSyncLoopStable);
  }, [syncSegmentFromTime, runSyncLoopStable]);

  // ── Pause: stop source, disconnect, and record position ─────────────
  const pause = useCallback(() => {
    const source = sourceNodeRef.current;
    const ctx = contextRef.current;
    const segments = lessonRef.current?.segments;
    if (!source) {
      setIsPlaying(false);
      cancelAnimationFrame(syncRafRef.current);
      return;
    }
    if (ctx) {
      const elapsed = ctx.currentTime - playbackStartTimeRef.current;
      startOffsetRef.current = Math.min(
        startOffsetRef.current + elapsed,
        totalDurationRef.current
      );
      // Update displayed segment to match paused position
      syncSegmentFromTime(startOffsetRef.current);
    }
    // Mark as intentional stop so onended doesn't trigger lesson complete or reset position
    intentionalStopRef.current = true;
    try {
      source.stop();
      source.disconnect();
    } catch {
      // already stopped
    }
    sourceNodeRef.current = null;
    setIsPlaying(false);
    cancelAnimationFrame(syncRafRef.current);
  }, [syncSegmentFromTime]);

  // ── Play / Pause button ───────────────────────────────────────────
  const handlePlayPause = useCallback(() => {
    if (isPlaying) {
      pause();
      return;
    }

    const segments = lessonRef.current?.segments;
    if (!segments?.length || !concatenatedRef.current) return;

    // At end (startOffset at or past duration): restart from beginning
    if (startOffsetRef.current >= totalDurationRef.current - 0.01) {
      startOffsetRef.current = 0;
    }

    play();
  }, [isPlaying, pause, play]);

  // ── Auto-play only once when lesson first becomes ready ─────────────
  useEffect(() => {
    if (!isReady || !lesson?.segments?.length || isPlaying || hasAutoPlayedRef.current) return;
    hasAutoPlayedRef.current = true;
    const timer = setTimeout(() => play(), 400);
    return () => clearTimeout(timer);
  }, [isReady, lesson?.segments?.length, isPlaying, play]);

  // ── Cleanup on unmount ─────────────────────────────────────────────
  useEffect(() => {
    return () => {
      cancelAnimationFrame(syncRafRef.current);
      const src = sourceNodeRef.current;
      if (src) {
        try {
          src.stop();
          src.disconnect();
        } catch {
          // ignore
        }
        sourceNodeRef.current = null;
      }
    };
  }, []);

  // ── Render ─────────────────────────────────────────────────────────
  if (!lesson?.segments?.length) {
    return (
      <div className="w-full max-w-3xl mx-auto aspect-video bg-[#F0EDE8] rounded-2xl border border-[#E7E5E4] flex items-center justify-center">
        <div className="text-center">
          <Play className="w-12 h-12 md:w-16 md:h-16 text-[#A8A29E] mx-auto mb-3" />
          <p className="text-[#78716C] text-sm md:text-base">
            Video will appear here
          </p>
        </div>
      </div>
    );
  }

  if (loadError) {
    return (
      <div className="w-full max-w-3xl mx-auto aspect-video bg-[#F0EDE8] rounded-2xl border border-[#E7E5E4] flex items-center justify-center">
        <div className="text-center">
          <AlertCircle className="w-12 h-12 md:w-16 md:h-16 text-[#A8A29E] mx-auto mb-3" />
          <p className="text-[#78716C] text-sm md:text-base">{loadError}</p>
        </div>
      </div>
    );
  }

  const segment = lesson.segments[currentIndex];

  return (
    <div className="w-full max-w-3xl mx-auto aspect-video bg-[#F0EDE8] rounded-2xl border border-[#E7E5E4] relative overflow-hidden">
      {/* Current segment image (synced by playback time) */}
      <div className="w-full h-full flex items-center justify-center">
        {segment?.imageUrl ? (
          <img
            key={currentIndex}
            src={segment.imageUrl}
            alt={`Segment ${currentIndex + 1}`}
            className="w-full h-full object-contain"
          />
        ) : (
          <div className="text-center p-8">
            <AlertCircle className="w-12 h-12 md:w-16 md:h-16 text-[#A8A29E] mx-auto mb-3" />
            <p className="text-[#78716C] text-sm md:text-base">
              No image available for this segment
            </p>
          </div>
        )}
      </div>

      {/* Play / Pause */}
      <div className="absolute bottom-0 left-0 p-4">
        <button
          onClick={handlePlayPause}
          disabled={!isReady}
          className="bg-white/90 hover:bg-white disabled:opacity-60 text-[#1C1917] rounded-full p-3 transition-colors shadow-lg"
          aria-label={isPlaying ? "Pause" : "Play"}
        >
          {isPlaying ? (
            <Pause className="w-6 h-6" />
          ) : (
            <Play className="w-6 h-6" />
          )}
        </button>
      </div>
    </div>
  );
};

export default VideoFrame;
