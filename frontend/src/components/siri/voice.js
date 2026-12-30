// Voice for Siri, using the browser's built-in Web Speech API (no extra packages, no API key).
//  - Speech-to-text: Chrome, Edge and Android Chrome (Safari partly). Needs microphone permission.
//  - Text-to-speech: all modern browsers; Hindi/Telugu need a matching voice on the device.
import { SPEECH_LANG } from "./siriText.js";

const Recognition = typeof window !== "undefined" ? window.SpeechRecognition || window.webkitSpeechRecognition : null;
export const canListen = !!Recognition;
export const canSpeak = typeof window !== "undefined" && "speechSynthesis" in window;

/**
 * Start listening. Returns a stop() function.
 * onText(text, isFinal) is called as the patient speaks; onEnd() when listening stops;
 * onError(code) with: not-allowed | no-speech | network | other
 */
export function listen(lang, { onText, onEnd, onError }) {
  if (!Recognition) {
    onError?.("unsupported");
    return () => {};
  }
  const rec = new Recognition();
  rec.lang = SPEECH_LANG[lang] || "en-IN";
  rec.interimResults = true;
  rec.continuous = false;
  rec.maxAlternatives = 1;
  let finalText = "";
  rec.onresult = (event) => {
    let interim = "";
    for (let i = event.resultIndex; i < event.results.length; i++) {
      const piece = event.results[i][0].transcript;
      if (event.results[i].isFinal) finalText += piece;
      else interim += piece;
    }
    onText?.((finalText + interim).trim(), false);
  };
  rec.onerror = (event) => {
    const code = ["not-allowed", "service-not-allowed"].includes(event.error) ? "not-allowed" : ["no-speech", "network", "aborted"].includes(event.error) ? event.error : "other";
    if (code !== "aborted") onError?.(code);
  };
  rec.onend = () => {
    if (finalText.trim()) onText?.(finalText.trim(), true);
    onEnd?.();
  };
  try {
    rec.start();
  } catch {
    onError?.("not-allowed");
    onEnd?.();
  }
  return () => {
    try {
      rec.stop();
    } catch {
      /* already stopped */
    }
  };
}

// ---------------- text-to-speech
let voicesCache = [];
function loadVoices() {
  if (!canSpeak) return [];
  const v = window.speechSynthesis.getVoices();
  if (v.length) voicesCache = v;
  return voicesCache;
}
if (canSpeak) {
  loadVoices();
  window.speechSynthesis.onvoiceschanged = loadVoices;
}

export function voiceFor(lang) {
  const code = (SPEECH_LANG[lang] || "en-IN").toLowerCase();
  const base = code.slice(0, 2);
  const voices = loadVoices();
  const rank = (v) => (/(google|microsoft|natural|neural)/i.test(v.name) ? 0 : 1) + (/female|woman|swara|heera|kalpana|shruti|raveena|aditi/i.test(v.name) ? -0.5 : 0);
  const exact = voices.filter((v) => v.lang.toLowerCase().replace("_", "-") === code).sort((a, b) => rank(a) - rank(b));
  if (exact.length) return exact[0];
  const sameLang = voices.filter((v) => v.lang.toLowerCase().startsWith(base)).sort((a, b) => rank(a) - rank(b));
  return sameLang[0] || null;
}

const RUPEES = { en: "rupees", hi: "रुपये", te: "రూపాయలు" };

// Remove markdown, emoji and symbols that sound odd when read aloud
export function speakableText(text, lang) {
  return (text || "")
    .replace(/\*\*|__|[*_`#]/g, "")
    .replace(/₹\s?(\d[\d,]*)/g, `$1 ${RUPEES[lang] || RUPEES.en}`)
    .replace(/\p{Extended_Pictographic}/gu, "")
    .replace(/^\s*-\s+/gm, "")
    .replace(/[“”"]/g, "")
    .replace(/\s*·\s*/g, ", ")
    .replace(/→/g, " ")
    .replace(/\n{2,}/g, ". ")
    .replace(/\n/g, ". ")
    .replace(/\s{2,}/g, " ")
    .trim();
}

// Chrome stops long utterances, so read sentence by sentence
function chunks(text) {
  const parts = text.split(/(?<=[.!?।])\s+/);
  const out = [];
  for (const p of parts) {
    if (p.length <= 180) out.push(p);
    else out.push(...p.match(/.{1,180}(\s|$)/g));
  }
  return out.filter((s) => s.trim());
}

/** Speak text; returns false if no voice exists for the language. onDone fires when finished or stopped. */
export function speak(text, lang, onDone) {
  if (!canSpeak) return false;
  const voice = voiceFor(lang);
  if (!voice && lang !== "en") return false;
  window.speechSynthesis.cancel();
  const pieces = chunks(speakableText(text, lang));
  if (!pieces.length) return true;
  pieces.forEach((piece, i) => {
    const u = new SpeechSynthesisUtterance(piece);
    if (voice) u.voice = voice;
    u.lang = voice ? voice.lang : SPEECH_LANG[lang] || "en-IN";
    u.rate = lang === "en" ? 1 : 0.95;
    if (i === pieces.length - 1) {
      u.onend = () => onDone?.();
      u.onerror = () => onDone?.();
    }
    window.speechSynthesis.speak(u);
  });
  return true;
}

export function stopSpeaking() {
  if (canSpeak) window.speechSynthesis.cancel();
}
