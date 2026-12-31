// Which word is said at which second? The Mac's own speech recognition, on this Mac only; it downloads nothing.
//
//   swiftc -parse-as-library -O scripts/analysis/documentary_words.swift -o data/film/words && data/film/words "documentary/voice/New Recording 22.m4a"
//
// Prints the start and end second of each word. If the English model is not on the Mac it says so and stops.
import AVFoundation
import Speech

@main struct Words {
  static func main() async throws {
    let installed = await SpeechTranscriber.installedLocales
    guard let us = installed.first(where: { $0.identifier(.bcp47) == "en-US" }) ?? installed.first(where: { $0.identifier(.bcp47).hasPrefix("en") }) else {
      print("no English model on this Mac; installed:", installed.map { $0.identifier }); return
    }
    let t = SpeechTranscriber(locale: us, transcriptionOptions: [], reportingOptions: [], attributeOptions: [.audioTimeRange])
    let a = SpeechAnalyzer(modules: [t])
    let file = try AVAudioFile(forReading: URL(fileURLWithPath: CommandLine.arguments[1]))
    let reader = Task { for try await r in t.results { for run in r.text.runs {
      if let s = run.audioTimeRange { print(String(format: "%6.2f %6.2f  ", s.start.seconds, s.end.seconds) + String(r.text[run.range].characters)) } } } }
    if let end = try await a.analyzeSequence(from: file) { try await a.finalizeAndFinish(through: end) } else { await a.cancelAndFinishNow() }
    try await reader.value
  }
}
