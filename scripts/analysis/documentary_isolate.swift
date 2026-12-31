// Can macOS's own voice isolation take the camera's noise out of the voice? Reads a wav, writes a wav of the same length. Nothing leaves this Mac.
//   swiftc -O scripts/analysis/documentary_isolate.swift -o data/film/isolate && data/film/isolate data/film/camera/voice.wav data/film/camera/voice_isolated.wav 100
// The last number is how much: 100 = only the voice, lower = some of the room stays.
import AVFoundation
import AudioToolbox
let a = CommandLine.arguments
let file = try AVAudioFile(forReading: URL(fileURLWithPath: a[1])), f = file.processingFormat, engine = AVAudioEngine(), player = AVAudioPlayerNode()
let unit = AVAudioUnitEffect(audioComponentDescription: AudioComponentDescription(componentType: kAudioUnitType_Effect, componentSubType: kAudioUnitSubType_AUSoundIsolation, componentManufacturer: kAudioUnitManufacturer_Apple, componentFlags: 0, componentFlagsMask: 0))
try engine.enableManualRenderingMode(.offline, format: f, maximumFrameCount: 4096)
engine.attach(player); engine.attach(unit); engine.connect(player, to: unit, format: f); engine.connect(unit, to: engine.mainMixerNode, format: f)
print("set", AudioUnitSetParameter(unit.audioUnit, AudioUnitParameterID(kAUSoundIsolationParam_WetDryMixPercent), kAudioUnitScope_Global, 0, Float(a[3])!, 0),
  AudioUnitSetParameter(unit.audioUnit, AudioUnitParameterID(kAUSoundIsolationParam_SoundToIsolate), kAudioUnitScope_Global, 0, Float(kAUSoundIsolationSoundType_Voice), 0))
try engine.start()
let whole = AVAudioPCMBuffer(pcmFormat: f, frameCapacity: AVAudioFrameCount(file.length) + 96000)!
try file.read(into: whole, frameCount: AVAudioFrameCount(file.length))
let real = Int(file.length); for i in real..<(real + 96000) { whole.floatChannelData![0][i] = 0 }; whole.frameLength = AVAudioFrameCount(real + 96000)   // silence at the end, so that a delay loses nothing
player.scheduleBuffer(whole); player.play()
var out: [Float] = []
let b = AVAudioPCMBuffer(pcmFormat: f, frameCapacity: 4096)!
while out.count < real + 90000 { if try engine.renderOffline(4096, to: b) == .success { out += UnsafeBufferPointer(start: b.floatChannelData![0], count: Int(b.frameLength)) } else { break } }
print("delay reported (s)", unit.auAudioUnit.latency)
let skip = Int(unit.auAudioUnit.latency * f.sampleRate), w = AVAudioPCMBuffer(pcmFormat: f, frameCapacity: AVAudioFrameCount(real))!
for i in 0..<real { w.floatChannelData![0][i] = i + skip < out.count ? out[i + skip] : 0 }; w.frameLength = AVAudioFrameCount(real)
do {   // closed at the end of this block, or the file stays empty
  let o = try AVAudioFile(forWriting: URL(fileURLWithPath: a[2]), settings: [AVFormatIDKey: kAudioFormatLinearPCM, AVSampleRateKey: f.sampleRate, AVNumberOfChannelsKey: 1, AVLinearPCMBitDepthKey: 16, AVLinearPCMIsFloatKey: false], commonFormat: .pcmFormatFloat32, interleaved: false)
  try o.write(from: w)
}
