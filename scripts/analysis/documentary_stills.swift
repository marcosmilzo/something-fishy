// What does the camera's video look like? Prints size and frame rate, saves a few frames as pictures.
//   swiftc -O scripts/analysis/documentary_stills.swift -o data/film/stills && data/film/stills documentary/video/DO01030011.MP4 data/film/camera/still 1 4 7 10
import AVFoundation
import AppKit
let a = CommandLine.arguments, asset = AVURLAsset(url: URL(fileURLWithPath: a[1])), done = DispatchSemaphore(value: 0)
Task {
  let t = try await asset.loadTracks(withMediaType: .video)[0]
  let (size, fps, turn, len) = (try await t.load(.naturalSize), try await t.load(.nominalFrameRate), try await t.load(.preferredTransform), try await asset.load(.duration))
  print("size", size, "frames a second", fps, "turned", turn, "seconds", len.seconds)
  let g = AVAssetImageGenerator(asset: asset); g.appliesPreferredTrackTransform = true; g.requestedTimeToleranceBefore = .zero; g.requestedTimeToleranceAfter = .zero
  for s in a.dropFirst(3) {
    let (i, _) = try await g.image(at: CMTime(seconds: Double(s)!, preferredTimescale: 600))
    try NSBitmapImageRep(cgImage: i).representation(using: .jpeg, properties: [.compressionFactor: 0.9])!.write(to: URL(fileURLWithPath: "\(a[2])_\(s).jpg"))
  }
  done.signal()
}
done.wait()
