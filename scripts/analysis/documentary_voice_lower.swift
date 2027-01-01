// Can a recording said with a higher voice be brought closer to the others? Lowers the pitch without changing the speed, and optionally the tone.
//
//   swiftc -O scripts/analysis/documentary_voice_lower.swift -o data/film/lower
//   data/film/lower IN.m4a OUT.wav -1.0 350:200:-2 750:500:-3
//
// Third value: semitones (-1 = one piano key down). Then tone changes, each CENTRE:WIDTH:DECIBELS in Hz. Uses only what is in macOS; nothing leaves this Mac.
// The result has the length of the input: the delay of the pitch unit is cut off. Same loudness is set again here (average of the whole file).
// Check it with documentary_voice_match.py (pitch, tone) and data/film/words (the words). More than about 2 semitones sounds artificial.
import AVFoundation

let a = CommandLine.arguments
let file = try AVAudioFile(forReading: URL(fileURLWithPath: a[1]))
let format = file.processingFormat, length = Int(file.length), rate = format.sampleRate
let engine = AVAudioEngine(), player = AVAudioPlayerNode(), pitch = AVAudioUnitTimePitch()
let tones = a.dropFirst(4).map { $0.split(separator: ":").map { Float($0)! } }
let eq = AVAudioUnitEQ(numberOfBands: max(1, tones.count))
pitch.pitch = Float(a[3])! * 100
pitch.overlap = 16
for (band, t) in zip(eq.bands, tones) {
  band.filterType = .parametric; band.frequency = t[0]; band.bandwidth = log2((t[0] + t[1] / 2) / (t[0] - t[1] / 2)); band.gain = t[2]; band.bypass = false
}
[player, pitch, eq].forEach { engine.attach($0) }
engine.connect(player, to: pitch, format: format); engine.connect(pitch, to: eq, format: format); engine.connect(eq, to: engine.mainMixerNode, format: format)
try engine.enableManualRenderingMode(.offline, format: format, maximumFrameCount: 4096)
try engine.start()
player.scheduleFile(file, at: nil); player.play()
let skip = Int((pitch.latency * rate).rounded())
var out: [Float] = []
let buffer = AVAudioPCMBuffer(pcmFormat: engine.manualRenderingFormat, frameCapacity: 4096)!
while out.count < length + skip {
  guard try engine.renderOffline(4096, to: buffer) == .success else { break }
  out += UnsafeBufferPointer(start: buffer.floatChannelData![0], count: Int(buffer.frameLength))
}
out = Array(out.dropFirst(skip).prefix(length))
file.framePosition = 0
let original = AVAudioPCMBuffer(pcmFormat: format, frameCapacity: AVAudioFrameCount(length))!
try file.read(into: original)
func loudness(_ x: some Sequence<Float>) -> Float { var s: Float = 0, n: Float = 0; for v in x { s += v * v; n += 1 }; return (s / n).squareRoot() }
let gain = loudness(UnsafeBufferPointer(start: original.floatChannelData![0], count: Int(original.frameLength))) / loudness(out)
let result = AVAudioPCMBuffer(pcmFormat: AVAudioFormat(standardFormatWithSampleRate: rate, channels: 1)!, frameCapacity: AVAudioFrameCount(out.count))!
result.frameLength = AVAudioFrameCount(out.count)
for i in out.indices { result.floatChannelData![0][i] = out[i] * gain }
let peak = out.map { abs($0 * gain) }.max()!
let settings: [String: Any] = [AVFormatIDKey: kAudioFormatLinearPCM, AVSampleRateKey: rate, AVNumberOfChannelsKey: 1, AVLinearPCMBitDepthKey: 24, AVLinearPCMIsFloatKey: false]
try AVAudioFile(forWriting: URL(fileURLWithPath: a[2]), settings: settings, commonFormat: .pcmFormatFloat32, interleaved: false).write(from: result)
print(String(format: "%@ semitones, delay cut %.3f s, peak %.1f dB, %.2f s", a[3], Double(skip) / rate, 20 * log10(peak), Double(out.count) / rate))
