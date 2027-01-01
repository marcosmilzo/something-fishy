// Question: can the screen recording of the 20 clips become a clean Full HD piece for the film?
// Cuts the seconds START to END, takes the 16:9 picture that begins at row TOP (see documentary_clips_edges.swift),
// makes it 1920 x 1080 at 30 pictures a second, and keeps the sound as it is. Never replaces a file.
// Run: swift scripts/analysis/documentary_clips_cut.swift documentary/video/clips_3.mov documentary/video/clips_ready.mp4 4.6 49.9 189
import AVFoundation

let a = CommandLine.arguments
let start = Double(a[3])!, end = Double(a[4])!, top = Double(a[5])!
let target = URL(fileURLWithPath: a[2])
if FileManager.default.fileExists(atPath: a[2]) { print("\(a[2]) is already there, nothing done"); exit(1) }
let done = DispatchSemaphore(value: 0)
Task {
  defer { done.signal() }
  do {
    let asset = AVURLAsset(url: URL(fileURLWithPath: a[1]))
    let track = try await asset.loadTracks(withMediaType: .video)[0]
    let size = try await track.load(.naturalSize), length = try await asset.load(.duration)
    let scale = 1920 / size.width
    let layer = AVMutableVideoCompositionLayerInstruction(assetTrack: track)
    layer.setTransform(CGAffineTransform(a: scale, b: 0, c: 0, d: scale, tx: 0, ty: -top * scale), at: .zero)
    let step = AVMutableVideoCompositionInstruction()
    step.timeRange = CMTimeRange(start: .zero, duration: length)
    step.layerInstructions = [layer]
    let picture = AVMutableVideoComposition()
    picture.renderSize = CGSize(width: 1920, height: 1080)
    picture.frameDuration = CMTime(value: 1, timescale: 30)
    picture.instructions = [step]
    let out = AVAssetExportSession(asset: asset, presetName: AVAssetExportPresetHighestQuality)!
    out.videoComposition = picture
    out.timeRange = CMTimeRange(start: CMTime(seconds: start, preferredTimescale: 600), end: CMTime(seconds: end, preferredTimescale: 600))
    try await out.export(to: target, as: .mp4)
    print("written: \(a[2]), \(String(format: "%.1f", end - start)) s")
  } catch { print("error: \(error)") }
}
done.wait()
