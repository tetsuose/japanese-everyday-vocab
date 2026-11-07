/* Speech rate policy for the study page.

   Web Speech rate 1 is the platform default. On macOS, Chrome and Safari map
   a rate below 1 onto AVSpeechUtterance's 0–0.5 range, where 0.5 is natural
   speed (Chromium content/browser/speech/tts_mac.mm; WebKit
   PlatformSpeechSynthesizerCocoa.mm). The old pair, 0.92 and 0.72, therefore
   became about 0.92x and 0.72x natural speed: slow was only ~1.28 times as
   long as normal, which does not sound slow on a short word.

   Slow stays at or above 0.5. Safari keeps the previous rate when a later
   utterance asks for less than 0.5 after one that was 0.5 or faster
   (https://codersblock.com/blog/javascript-text-to-speech-and-its-many-quirks/).

   com.apple.eloquence.ja-JP.Eddy drops a non-default rate on later utterances
   (WebKit bug 282920). Prefer another installed Japanese voice when one exists.
   The whole string is spoken once; slow is not made by inserting silence or
   splitting the text into characters.
*/
(function (root) {
  const NORMAL_RATE = 1;
  const SLOW_RATE = 0.6;

  function japaneseVoices(voices) {
    return (voices || []).filter((voice) => voice && voice.lang && String(voice.lang).toLowerCase().startsWith("ja"));
  }

  function voiceScore(voice) {
    const blob = `${voice.name || ""} ${voice.voiceURI || ""}`.toLowerCase();
    let score = 0;
    if (String(voice.lang || "").toLowerCase() === "ja-jp") score += 4;
    if (voice.localService) score += 2;
    if (voice.default) score += 1;
    if (blob.includes("kyoko") || blob.includes("otoya")) score += 3;
    if (blob.includes("eddy") || blob.includes("eloquence")) score -= 8;
    return score;
  }

  function pickJapaneseVoice(voices) {
    let best = null;
    let bestScore = -Infinity;
    for (const voice of japaneseVoices(voices)) {
      const score = voiceScore(voice);
      if (score > bestScore) {
        best = voice;
        bestScore = score;
      }
    }
    return best;
  }

  function speechPlan(word, kind) {
    const name = String(kind || "");
    const slow = name.endsWith("slow");
    const text = name.startsWith("word")
      ? (word && (word.speak || word.kana)) || ""
      : (word && word.example && word.example.ja) || "";
    return {
      text: String(text),
      rate: slow ? SLOW_RATE : NORMAL_RATE,
      slow,
    };
  }

  // Voice first, then rate. Apple's AVSpeechUtterance contract is to choose
  // the voice and then set rate; assigning the voice can otherwise leave the
  // rate at the voice default.
  function prepareUtterance(utterance, rate, voices) {
    utterance.lang = "ja-JP";
    const voice = pickJapaneseVoice(voices);
    if (voice) utterance.voice = voice;
    utterance.rate = rate;
    return voice;
  }

  root.SeikatsuSpeech = {
    NORMAL_RATE,
    SLOW_RATE,
    japaneseVoices,
    pickJapaneseVoice,
    speechPlan,
    prepareUtterance,
  };
})(typeof globalThis !== "undefined" ? globalThis : this);
