// Question: in the screen recording of the clips, where is the picture (without the black bars),
// and at which second does it start and end?
// Run: swift scripts/analysis/documentary_clips_edges.swift documentary/video/clips_3.mov [START END]
// START END: seconds between which the box is measured (without the title page after the clips)
// Prints: first and last second with a picture, and the box of everything brighter than black
// (the small dot of macOS in the top right corner is left out: only rows that are bright in many places count).
import AVFoundation

let path = CommandLine.arguments[1]
let from = CommandLine.arguments.count > 3 ? Double(CommandLine.arguments[2])! : 0, to = CommandLine.arguments.count > 3 ? Double(CommandLine.arguments[3])! : 1e9
let asset = AVURLAsset(url: URL(fileURLWithPath: path))
let done = DispatchSemaphore(value: 0)
Task {
  defer { done.signal() }
  do {
    let track = try await asset.loadTracks(withMediaType: .video)[0]
    let reader = try AVAssetReader(asset: asset)
    let out = AVAssetReaderTrackOutput(track: track, outputSettings: [kCVPixelBufferPixelFormatTypeKey as String: kCVPixelFormatType_420YpCbCr8BiPlanarFullRange])
    out.alwaysCopiesSampleData = false
    reader.add(out); reader.startReading()
    var box = (x0: Int.max, x1: -1, y0: Int.max, y1: -1), rows: [Int: Int] = [:], shown = false, n = 0, last = 0.0
    while let s = out.copyNextSampleBuffer() {
      guard let p = CMSampleBufferGetImageBuffer(s) else { continue }
      n += 1
      let t = CMSampleBufferGetPresentationTimeStamp(s).seconds
      CVPixelBufferLockBaseAddress(p, .readOnly)
      let w = CVPixelBufferGetWidthOfPlane(p, 0), h = CVPixelBufferGetHeightOfPlane(p, 0), row = CVPixelBufferGetBytesPerRowOfPlane(p, 0)
      let b = CVPixelBufferGetBaseAddressOfPlane(p, 0)!.assumingMemoryBound(to: UInt8.self)
      func rowBright(_ y: Int) -> Bool { var k = 0; for x in stride(from: 0, to: w, by: 8) where b[y * row + x] > 30 { k += 1 }; return k > w / 8 / 10 }
      func colBright(_ x: Int) -> Bool { var k = 0; for y in stride(from: 0, to: h, by: 8) where b[y * row + x] > 30 { k += 1 }; return k > h / 8 / 10 }
      var bright = false
      for y in stride(from: 0, to: h, by: 40) where rowBright(y) { bright = true; break }
      if bright {
        if n % 15 == 0, t >= from, t <= to {
          rows[(0..<h).first(where: rowBright) ?? -1, default: 0] += 1
          if let y = (0..<h).first(where: rowBright) { box.y0 = min(box.y0, y) }
          if let y = (0..<h).last(where: rowBright) { box.y1 = max(box.y1, y) }
          if let x = (0..<w).first(where: colBright) { box.x0 = min(box.x0, x) }
          if let x = (0..<w).last(where: colBright) { box.x1 = max(box.x1, x) }
        }
      }
      if bright != shown { print(String(format: "%6.2f s  %@", t, bright ? "picture" : "black")); shown = bright }
      last = t
      CVPixelBufferUnlockBaseAddress(p, .readOnly)
    }
    print("frames \(n), last at \(String(format: "%.2f", last)) s, picture x \(box.x0) to \(box.x1), y \(box.y0) to \(box.y1)")
    print("top edge, most often: " + rows.sorted { $0.value > $1.value }.prefix(5).map { "\($0.key) (\($0.value)x)" }.joined(separator: ", "))
    if reader.status == .failed { print("reading stopped: \(String(describing: reader.error))") }
  } catch { print("error: \(error)") }
}
done.wait()
