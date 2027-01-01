// Question: can the 20 clips be shown without the names of other people (opponents, donors) and without the word "Cheater" next to a board?
// Blurs fixed boxes in seven clips of documentary/video/clips_ready.mp4, each only while its clip runs; everything else and the sound stay as they are.
// The boxes were read off full-size stills; the pictures do not move inside a clip. clips_ready.mp4 is kept.
// Run: swiftc -O scripts/analysis/documentary_clips_blur.swift -o data/film/clips_blur && data/film/clips_blur documentary/video/clips_ready.mp4 documentary/video/clips_blurred.mp4
import AVFoundation
import CoreImage

// first picture, picture after the last, then left, top, right, bottom in the 1920 x 1080 picture
let BOXES: [(Int, Int, CGFloat, CGFloat, CGFloat, CGFloat)] = [
  (8, 236, 986, 0, 1356, 64),          // Hikaru Nakamura: the opponent
  (236, 428, 1116, 200, 1412, 268),    // Aman Hambleton: the opponent
  (428, 578, 118, 6, 622, 118),        // Levy Rozman: two donors
  (680, 767, 148, 22, 472, 84),        // Anna Cramling: the opponent
  (680, 767, 1330, 472, 1421, 560),    // the opponent's photo in the game review
  (767, 837, 70, 900, 506, 988),       // Eric Hansen: the opponent
  (767, 837, 58, 473, 786, 523),       // the caption that calls them a cheater
  (837, 910, 950, 0, 1132, 49),        // Oleksandr Bortnyk: the opponent
  (837, 910, 164, 125, 840, 176),      // the caption that calls them a cheater
  (988, 1013, 168, 776, 448, 864),     // Eric Rosen: viewers
  (988, 1013, 1466, 808, 1598, 834),   // the opponent
  (988, 1013, 1736, 906, 1916, 996),   // donors
  (988, 1013, 1496, 996, 1916, 1076),  // donors
]
let a = CommandLine.arguments
let to = URL(fileURLWithPath: a[2]), half = URL(fileURLWithPath: a[2] + ".part.mp4")
let done = DispatchSemaphore(value: 0)
Task {
  defer { done.signal() }
  do {
    let asset = AVURLAsset(url: URL(fileURLWithPath: a[1]))
    let picture = try await AVMutableVideoComposition.videoComposition(with: asset) { r in
      let n = Int((r.compositionTime.seconds * 30).rounded()), h = r.sourceImage.extent.height
      var out = r.sourceImage
      for (from, until, x0, y0, x1, y1) in BOXES where n >= from && n < until {
        let box = CGRect(x: x0, y: h - y1, width: x1 - x0, height: y1 - y0)
        // big squares first, then a blur: a blur alone can partly be undone
        let soft = r.sourceImage.cropped(to: box).clampedToExtent()
          .applyingFilter("CIPixellate", parameters: [kCIInputScaleKey: 30, kCIInputCenterKey: CIVector(x: box.midX, y: box.midY)])
          .applyingGaussianBlur(sigma: 14).cropped(to: box)
        out = soft.composited(over: out)
      }
      r.finish(with: out.cropped(to: r.sourceImage.extent), context: nil)
    }
    picture.frameDuration = CMTime(value: 1, timescale: 30)
    try? FileManager.default.removeItem(at: half)
    let out = AVAssetExportSession(asset: asset, presetName: AVAssetExportPresetHighestQuality)!
    out.videoComposition = picture
    try await out.export(to: half, as: .mp4)
    _ = try? FileManager.default.removeItem(at: to)
    try FileManager.default.moveItem(at: half, to: to)
    print("written: \(a[2])")
  } catch { print("error: \(error)"); exit(1) }
}
done.wait()
