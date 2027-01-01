// Question: which part of a video flickers?
// A point flickers when it gets brighter and darker again (or the other way round) from one picture to the next. Something that only moves past or fades does that once; a flicker does it again and again.
// Prints, second by second, how strong that back and forth is, averaged over the picture (0 = calm, brightness runs from 0 to 255), and how often the whole picture's brightness turns round.
//   swiftc -O scripts/analysis/documentary_flicker.swift -o data/film/flicker
//   data/film/flicker VIDEO [FROM TO]        seconds; without them the entire video
import AVFoundation

let a = CommandLine.arguments, W = 960, H = 540
func run() async throws {
    let asset = AVURLAsset(url: URL(fileURLWithPath: a[1])), t = try await asset.loadTracks(withMediaType: .video)[0], r = try AVAssetReader(asset: asset)
    let from = a.count > 3 ? Double(a[2])! : 0, to = a.count > 3 ? Double(a[3])! : try await asset.load(.duration).seconds
    r.timeRange = CMTimeRange(start: CMTime(seconds: from, preferredTimescale: 600), end: CMTime(seconds: to, preferredTimescale: 600))
    let o = AVAssetReaderTrackOutput(track: t, outputSettings: [kCVPixelBufferPixelFormatTypeKey as String: kCVPixelFormatType_420YpCbCr8BiPlanarVideoRange, kCVPixelBufferWidthKey as String: W, kCVPixelBufferHeightKey as String: H])
    r.add(o); r.startReading()
    var one = [Int32](), two = [Int32](), means = [Double](), sums = [Int: (Double, Int, Int)]()
    while let s = o.copyNextSampleBuffer() {
        guard let b = CMSampleBufferGetImageBuffer(s) else { continue }
        let second = Int(CMSampleBufferGetPresentationTimeStamp(s).seconds); CVPixelBufferLockBaseAddress(b, .readOnly)
        let p = CVPixelBufferGetBaseAddressOfPlane(b, 0)!.assumingMemoryBound(to: UInt8.self), row = CVPixelBufferGetBytesPerRowOfPlane(b, 0)
        var now = [Int32](repeating: 0, count: W * H), total = 0
        for y in 0..<H { for x in 0..<W { let v = Int32(p[y * row + x]); now[y * W + x] = v; total += Int(v) } }
        CVPixelBufferUnlockBaseAddress(b, .readOnly); means.append(Double(total) / Double(W * H))
        if !two.isEmpty {
            var back = 0
            for i in 0..<(W * H) { let u = one[i] - two[i], v = now[i] - one[i]; if (u > 0 && v < 0) || (u < 0 && v > 0) { back += Int(min(abs(u), abs(v))) } }
            let k = means.count, turned = (means[k - 1] - means[k - 2]) * (means[k - 2] - means[k - 3]) < -0.0004 ? 1 : 0, old = sums[second] ?? (0, 0, 0)
            sums[second] = (old.0 + Double(back) / Double(W * H), old.1 + 1, old.2 + turned)
        }
        two = one; one = now
    }
    for k in sums.keys.sorted() { let (v, n, turns) = sums[k]!; print(String(format: "%2d:%02d  back and forth %.3f  brightness turned %2d times", k / 60, k % 60, v / Double(n), turns)) }
}
let done = DispatchSemaphore(value: 0)
Task { do { try await run() } catch { print("stopped: \(error)") }; done.signal() }
done.wait()
