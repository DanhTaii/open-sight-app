import * as Speech from 'expo-speech';

// Switch voices for common English terms and capitalized acronyms.
const englishTerms = /\b(?:API|OCR|AI|CPU|GPU|HTTP|HTML|PDF|USB|OpenSight|machine learning|deep learning|artificial intelligence|text to speech|text recognition|computer vision|software|hardware|database|framework|mobile|data|model)\b/g;

export interface SpeechPart { text: string; language: 'vi-VN' | 'en-US' }
export function speechParts(text: string): SpeechPart[] {
  const parts: SpeechPart[] = [];
  const add = (value: string, language: SpeechPart['language']) => {
    let remaining = value.trim();
    while (remaining) {
      let end = Math.min(600, Speech.maxSpeechInputLength, remaining.length);
      if (end < remaining.length) {
        const boundary = remaining.lastIndexOf(' ', end);
        if (boundary > end / 2) end = boundary;
      }
      parts.push({ text: remaining.slice(0, end), language });
      remaining = remaining.slice(end).trim();
    }
  };
  let last = 0;
  for (const match of text.matchAll(englishTerms)) {
    const start = match.index ?? 0;
    add(text.slice(last, start), 'vi-VN');
    add(match[0], 'en-US');
    last = start + match[0].length;
  }
  add(text.slice(last), 'vi-VN');
  return parts;
}

export interface VoiceSettings {
  rate: number;
  pitch: number;
  volume: number;
  voice?: string;
}
