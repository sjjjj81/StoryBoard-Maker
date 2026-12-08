"""Sentence timestamp generation from word-level transcription data."""

from dataclasses import dataclass
from typing import Any, Optional

from app.services.transcription_errors import TranscriptionFailureError


# Punctuation that strongly indicates sentence boundaries
SENTENCE_END_PUNCTUATION = {".", "?", "!"}

# Common abbreviations that should not end sentences
COMMON_ABBREVIATIONS = {
    "mr.", "mrs.", "ms.", "dr.", "prof.", "sr.", "jr.",
    "vs.", "etc.", "e.g.", "i.e.", "cf.", "viz.",
    "jan.", "feb.", "mar.", "apr.", "jun.", "jul.",
    "aug.", "sep.", "oct.", "nov.", "dec.",
    "mon.", "tue.", "wed.", "thu.", "fri.", "sat.", "sun.",
    "st.", "ave.", "blvd.", "rd.", "ltd.", "inc.", "corp.",
    "u.s.", "u.k.", "u.n.", "n.a.", "p.m.", "a.m.",
}

# Characters that may appear inside a sentence without ending it
INTERIOR_PUNCTUATION = {",", ";", ":", "(", ")", "[", "]", '"', "'", "—", "–"}


@dataclass
class Sentence:
    """Represents a sentence with timing information."""
    start: float
    end: float
    text: str
    words: list[dict[str, Any]] = None

    def __post_init__(self):
        if self.words is None:
            self.words = []

    def to_dict(self) -> dict[str, Any]:
        return {
            "start": round(self.start, 2),
            "end": round(self.end, 2),
            "text": self.text.strip(),
            "words": self.words,
        }


class SentenceBuilder:
    """Builds sentence-level timestamps from word-level transcription data."""

    def __init__(
        self,
        pause_threshold: float = 1.0,
        max_sentence_duration: float = 30.0,
        fallback_segment_threshold: float = 5.0,
    ):
        """
        Args:
            pause_threshold: Seconds of silence between words to trigger a sentence break.
            max_sentence_duration: Maximum duration for a single sentence before forced break.
            fallback_segment_threshold: If no word timestamps, use segment timestamps when
                                        segment duration is under this threshold.
        """
        self.pause_threshold = pause_threshold
        self.max_sentence_duration = max_sentence_duration
        self.fallback_segment_threshold = fallback_segment_threshold

    def build_sentences(self, words: list[dict[str, Any]]) -> list[Sentence]:
        """Build sentences from word-level timestamps.

        Args:
            words: List of word dicts with keys: word, start, end, probability.

        Returns:
            List of Sentence objects with start, end, text, and words.
        """
        if not words:
            return []

        # Filter out words without valid timestamps
        valid_words = [
            w for w in words
            if w.get("start") is not None and w.get("end") is not None
        ]

        if not valid_words:
            return []

        # Sort words by start time to ensure chronological order
        valid_words.sort(key=lambda w: w.get("start", 0))

        sentences = []
        current_words = []
        sentence_start = valid_words[0]["start"]

        for i, word in enumerate(valid_words):
            current_words.append(word)

            word_text = word.get("word", "").strip()
            is_last = i == len(valid_words) - 1
            next_word = valid_words[i + 1] if not is_last else None

            # Determine if this word ends a sentence
            should_break = False

            if is_last:
                should_break = True
            else:
                pause = next_word["start"] - word["end"]

                # Check for sentence-ending punctuation
                ends_with_punct = any(
                    word_text.rstrip().endswith(p) for p in SENTENCE_END_PUNCTUATION
                )

                # Check for abbreviation exception
                is_abbrev = word_text.lower() in COMMON_ABBREVIATIONS

                # Check pause threshold
                long_pause = pause >= self.pause_threshold

                # Check max sentence duration
                too_long = word["end"] - sentence_start >= self.max_sentence_duration

                if ends_with_punct and not is_abbrev:
                    should_break = True
                elif long_pause:
                    should_break = True
                elif too_long:
                    should_break = True

            if should_break:
                sentence_text = " ".join(w.get("word", "") for w in current_words).strip()
                # Normalize whitespace
                import re
                sentence_text = re.sub(r'\s+', ' ', sentence_text).strip()
                if sentence_text:
                    sentences.append(Sentence(
                        start=round(sentence_start, 2),
                        end=round(current_words[-1]["end"], 2),
                        text=sentence_text,
                        words=current_words.copy(),
                    ))

                # Reset for next sentence
                if not is_last:
                    sentence_start = next_word["start"]
                    current_words = []

        return sentences

    def build_from_segments(
        self,
        segments: list[dict[str, Any]],
        words: Optional[list[dict[str, Any]]] = None
    ) -> list[Sentence]:
        """Build sentences from segments, with fallback to segment-level timing.

        If words have valid timestamps, use word-level sentence building.
        Otherwise, fall back to segment-level timestamps for short segments.

        Args:
            segments: List of segment dicts with start, end, text.
            words: Optional list of word dicts.

        Returns:
            List of Sentence objects.
        """
        if words and any(w.get("start") is not None and w.get("end") is not None for w in words):
            return self.build_sentences(words)

        # Fallback: use segment boundaries as sentences
        # Only for segments under the threshold
        fallback_sentences = []
        for seg in segments:
            seg_start = seg.get("start", 0)
            seg_end = seg.get("end", 0)
            seg_duration = seg_end - seg_start

            if seg_duration <= self.fallback_segment_threshold and seg.get("text"):
                text = seg["text"].strip()
                if text:
                    fallback_sentences.append(Sentence(
                        start=round(seg_start, 2),
                        end=round(seg_end, 2),
                        text=text,
                        words=[],
                    ))

        if not fallback_sentences and segments:
            # If all segments exceed threshold, use the first one anyway
            seg = segments[0]
            if seg.get("text"):
                fallback_sentences.append(Sentence(
                    start=round(seg.get("start", 0), 2),
                    end=round(seg.get("end", 0), 2),
                    text=seg["text"].strip(),
                    words=[],
                ))

        return fallback_sentences


def build_sentences_from_result(result, config: Optional[dict] = None) -> list[Sentence]:
    """Convenience function to build sentences from a TranscriptionResult.

    Args:
        result: TranscriptionResult object with words and segments.
        config: Optional config dict with pause_threshold, max_sentence_duration.

    Returns:
        List of Sentence objects.
    """
    cfg = config or {}
    builder = SentenceBuilder(
        pause_threshold=cfg.get("pause_threshold", 1.0),
        max_sentence_duration=cfg.get("max_sentence_duration", 30.0),
        fallback_segment_threshold=cfg.get("fallback_segment_threshold", 5.0),
    )
    return builder.build_from_segments(result.segments, result.words)