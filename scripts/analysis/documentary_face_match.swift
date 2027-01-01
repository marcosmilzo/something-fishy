// Question: does the owner's face have the same size, place and colour in the pieces on camera?
// Run: swiftc -O scripts/analysis/documentary_face_match.swift -o data/film/face_match && data/film/face_match documentary/video/closer_*.mp4
// For a picture every 0.5 s: eyes (middle between them), eyes to chin, in pixels of 1920 x 1080 from the top left (macOS Vision, on this Mac only);
// colour = average red, green, blue (0 to 255) of both cheeks, and of the hoodie below the chin. Prints the median of each file.
import AVFoundation
import CoreImage
import Vision

func median(_ x: [Double]) -> Double { let s = x.sorted(); return s.isEmpty ? .nan : s[s.count / 2] }
let ctx = CIContext(), done = DispatchSemaphore(value: 0)
func colour(_ i: CGImage, _ r: CGRect) -> [Double] {        // r from the top left
  let c = CIImage(cgImage: i), q = CGRect(x: r.minX, y: Double(i.height) - r.maxY, width: r.width, height: r.height)
  var b = [UInt8](repeating: 0, count: 4)
  ctx.render(c.applyingFilter("CIAreaAverage", parameters: ["inputExtent": CIVector(cgRect: q)]), toBitmap: &b, rowBytes: 4, bounds: CGRect(x: 0, y: 0, width: 1, height: 1), format: .RGBA8, colorSpace: i.colorSpace)
  return b.prefix(3).map(Double.init)
}
Task {
  defer { done.signal() }
  do {
    for path in CommandLine.arguments.dropFirst() {
      let asset = AVURLAsset(url: URL(fileURLWithPath: path)), g = AVAssetImageGenerator(asset: asset), length = try await asset.load(.duration).seconds
      var v: [[Double]] = []
      for t in stride(from: 0.2, to: length - 0.2, by: 0.5) {
        let i = try await g.image(at: CMTime(seconds: t, preferredTimescale: 600)).image, q = VNDetectFaceLandmarksRequest()
        try VNImageRequestHandler(cgImage: i).perform([q])
        guard let f = q.results?.first, let l = f.landmarks, let e1 = l.leftPupil, let e2 = l.rightPupil, let c = l.faceContour else { continue }
        let size = CGSize(width: i.width, height: i.height), h: Double = Double(i.height)
        let a: CGPoint = e1.pointsInImage(imageSize: size)[0], b: CGPoint = e2.pointsInImage(imageSize: size)[0]
        let low: CGFloat = c.pointsInImage(imageSize: size).map { $0.y }.min()!
        let x: Double = Double(a.x + b.x) / 2, y: Double = h - Double(a.y + b.y) / 2, d: Double = h - Double(low) - y
        let side: Double = d * 0.16, top: Double = y + d * 0.28
        let k1: [Double] = colour(i, CGRect(x: x - d * 0.36, y: top, width: side, height: side))
        let k2: [Double] = colour(i, CGRect(x: x + d * 0.2, y: top, width: side, height: side))
        let cloth: [Double] = colour(i, CGRect(x: x - 100, y: 1020, width: 200, height: 50))
        var row: [Double] = [x, y, d]
        for k in 0..<3 { row.append((k1[k] + k2[k]) / 2) }
        v.append(row + cloth)
      }
      var m: [Double] = []
      for k in 0..<9 { m.append(median(v.map { $0[k] })) }
      let n: [String] = m.map { String(format: "%.0f", $0) }
      print((path as NSString).lastPathComponent, "\(v.count) pictures; eyes at", n[0], n[1], "; eyes to chin", n[2], "; cheeks", n[3], n[4], n[5], "; hoodie", n[6], n[7], n[8])
    }
  } catch { print("error: \(error)") }
}
done.wait()
