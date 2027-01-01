// Can the owner stand in the film without the room behind? Cuts the person out of the camera's video, picture by picture, and puts them into the film's water, next to a slide.
//
//   swiftc -O scripts/analysis/documentary_camera.swift -o data/film/camera_test
//   data/film/camera_test documentary/video/DO01030011.MP4 data/film/01_two_moves.mp4 data/film/camera/voice_ready.m4a 1.0 11.0 documentary/video/test_with_background_removed.mp4
//
// Before it: documentary_sync.py, documentary_voice.py (same seconds), documentary_videos.swift for the slide. Uses only macOS (Vision for the cut-out); nothing leaves this Mac.
// With "alone" as a last word: the person in the middle, over the second video (the film's moving water, documentary_water.py) from the first picture to the last:
//   data/film/camera_test documentary/video/DO01030013.MP4 data/film/water/01_two_moves.mp4 data/film/camera/voice_ready.m4a 32.6 44.5 documentary/video/opening.mp4 alone
// Two numbers after "alone" are for another day's light: how much brighter (default 0.3) and how far to the right in pixels (default 60); then the repairs made for take 4 (yellow door, elbow) are left out:
//   data/film/camera_test documentary/video/DO01030014.MP4 data/film/water/01_two_moves.mp4 data/film/camera/v14/voice_ready.m4a 32.63 40.45 documentary/video/piece_1_opening.mp4 alone 0.8 -18
// Two more: how much closer (1.35 = the person 35% bigger, the water stays) and how many pixels down, so that the head keeps some space above it.
// And "room" as the very last word: nothing is cut out, the real room stays behind the person; light, place and size as given. The autofocus' zooming is undone with still.txt
// (documentary_still.py), which lies next to the sound file.
// Without "alone": first the real room, then the water takes over from left to right, then the person moves aside and the slide comes in at five times its speed, to fit the short test.
import AVFoundation
import AppKit
import CoreImage
import Vision

let a = CommandLine.arguments, W = 1920.0, H = 1080.0, from = Double(a[4])!, to = Double(a[5])!, out = URL(fileURLWithPath: a[6])
let frame = CGRect(x: 0, y: 0, width: W, height: H), rgb = CGColorSpace(name: CGColorSpace.itur_709)!, ctx = CIContext(options: [.workingColorSpace: rgb])
let WATER = (2.0, 3.6), ASIDE = (5.0, 6.2)                                                 // seconds in the test
let alone = a.count > 7 && a[7] == "alone"
let other = a.count > 9, brighter = other ? Double(a[8])! : 0.3, right = other ? Double(a[9])! : 60, closer = a.count > 11 ? Double(a[10])! : 1, down = a.count > 11 ? Double(a[11])! : 0
let room = a.last == "room"
let still: [[Double]] = room ? try String(contentsOf: URL(fileURLWithPath: a[3]).deletingLastPathComponent().appendingPathComponent("still.txt"), encoding: .utf8).split(separator: "\n").map { $0.split(separator: " ").map { Double($0)! } } : []
let ease = { (t: Double, s: (Double, Double)) -> Double in let k = min(1, max(0, (t - s.0) / (s.1 - s.0))); return k * k * (3 - 2 * k) }

let water: CIImage = {                                                                    // the same colours as the slides
  let c = CGContext(data: nil, width: 1920, height: 1080, bitsPerComponent: 8, bytesPerRow: 0, space: rgb, bitmapInfo: CGImageAlphaInfo.premultipliedLast.rawValue)!
  let col = [0x12495a, 0x08222b, 0x04161c].map { v in CGColor(colorSpace: rgb, components: [16, 8, 0].map { CGFloat((v >> $0) & 255) / 255 } + [1])! }
  c.drawLinearGradient(CGGradient(colorsSpace: rgb, colors: col as CFArray, locations: [0, 0.55, 1])!, start: CGPoint(x: 0, y: H), end: .zero, options: [])
  return CIImage(cgImage: c.makeImage()!)
}()
let card: CIImage = {                                                                     // round corners for the slide
  let c = CGContext(data: nil, width: 1920, height: 1080, bitsPerComponent: 8, bytesPerRow: 0, space: CGColorSpaceCreateDeviceGray(), bitmapInfo: 0)!
  c.setFillColor(gray: 1, alpha: 1); c.addPath(CGPath(roundedRect: frame, cornerWidth: 28, cornerHeight: 28, transform: nil)); c.fillPath(); return CIImage(cgImage: c.makeImage()!)
}()

func reader(_ path: String, _ start: Double) async throws -> (AVAssetReader, AVAssetReaderTrackOutput) {
  let s = AVURLAsset(url: URL(fileURLWithPath: path)), r = try AVAssetReader(asset: s)
  let o = AVAssetReaderTrackOutput(track: try await s.loadTracks(withMediaType: .video)[0], outputSettings: [kCVPixelBufferPixelFormatTypeKey as String: kCVPixelFormatType_32BGRA])
  r.timeRange = CMTimeRange(start: CMTime(seconds: start, preferredTimescale: 30000), duration: .positiveInfinity); r.add(o); r.startReading(); return (r, o)
}
func mask(_ p: CVPixelBuffer, _ q: VNGeneratePersonSegmentationRequest, _ h: VNSequenceRequestHandler) throws -> CIImage {
  try h.perform([q], on: p); let m = CIImage(cvPixelBuffer: q.results![0].pixelBuffer)
  return m.transformed(by: CGAffineTransform(scaleX: W / m.extent.width, y: H / m.extent.height)).cropped(to: frame)
    .applyingFilter("CIColorPolynomial", parameters: ["inputRedCoefficients": CIVector(x: -0.18, y: 1.18, z: 0, w: 0), "inputGreenCoefficients": CIVector(x: -0.18, y: 1.18, z: 0, w: 0), "inputBlueCoefficients": CIVector(x: -0.18, y: 1.18, z: 0, w: 0)])
    .applyingFilter("CIColorClamp")                                                       // a little tighter, so that no white wall shines around the edge
}

// Take 4: a lit door behind the left side of the hair, and a scrap of the room at the elbow (places in the camera's picture, from the bottom left).
func soft(_ r: CGRect, _ s: Double) -> CIImage { CIImage(color: .white).cropped(to: r).composited(over: CIImage(color: .black)).applyingGaussianBlur(sigma: s).cropped(to: frame) }
let hair = soft(CGRect(x: 560, y: 590, width: 260, height: 490), 20), elbow = soft(CGRect(x: 1290, y: -40, width: 400, height: 170), 8)
func grow(_ m: CIImage, _ r: Double, _ name: String) -> CIImage { m.clampedToExtent().applyingFilter(name, parameters: ["inputRadius": r]).cropped(to: frame) }
func tidy(_ m: CIImage) -> CIImage {
  if other { return grow(m, 5, "CIMorphologyMinimum").clampedToExtent().applyingGaussianBlur(sigma: 1.2).cropped(to: frame) }
                                                    // 3 pixels tighter; thin pieces at the elbow go
  let opened = grow(grow(m, 22, "CIMorphologyMinimum"), 22, "CIMorphologyMaximum")
  let one = opened.applyingFilter("CIBlendWithMask", parameters: ["inputBackgroundImage": m, "inputMaskImage": elbow])
  return grow(one, 3, "CIMorphologyMinimum").clampedToExtent().applyingGaussianBlur(sigma: 1.2).cropped(to: frame)
}
func unlit(_ me: CIImage, _ m: CIImage) -> CIImage {                                      // the hair's left edge: less yellow, darker
  let inside = grow(m, 16, "CIMorphologyMinimum").clampedToExtent().applyingGaussianBlur(sigma: 7).cropped(to: frame)
  let dark = me.applyingFilter("CIColorControls", parameters: ["inputSaturation": 0.25]).applyingFilter("CIExposureAdjust", parameters: ["inputEV": -1.0])
  let fixed = me.applyingFilter("CIBlendWithMask", parameters: ["inputBackgroundImage": dark, "inputMaskImage": inside])
  return fixed.applyingFilter("CIBlendWithMask", parameters: ["inputBackgroundImage": me, "inputMaskImage": hair])
}

let done = DispatchSemaphore(value: 0)
Task {
  do {
    let silent = out.deletingLastPathComponent().appendingPathComponent(".silent_" + out.lastPathComponent)
    for f in [silent, out] { try? FileManager.default.removeItem(at: f) }                 // only this test's own two files
    let (r1, cam) = try await reader(a[1], from), (r2, slide) = try await reader(a[2], alone ? 1 : 0); defer { r1.cancelReading(); r2.cancelReading() }
    let w = try AVAssetWriter(outputURL: silent, fileType: .mp4)
    let i = AVAssetWriterInput(mediaType: .video, outputSettings: [AVVideoCodecKey: AVVideoCodecType.h264, AVVideoWidthKey: W, AVVideoHeightKey: H, AVVideoCompressionPropertiesKey: [AVVideoAverageBitRateKey: 14_000_000],
      AVVideoColorPropertiesKey: [AVVideoColorPrimariesKey: AVVideoColorPrimaries_ITU_R_709_2, AVVideoTransferFunctionKey: AVVideoTransferFunction_ITU_R_709_2, AVVideoYCbCrMatrixKey: AVVideoYCbCrMatrix_ITU_R_709_2]])
    i.expectsMediaDataInRealTime = false
    let ad = AVAssetWriterInputPixelBufferAdaptor(assetWriterInput: i, sourcePixelBufferAttributes: [kCVPixelBufferPixelFormatTypeKey as String: kCVPixelFormatType_32BGRA, kCVPixelBufferWidthKey as String: W, kCVPixelBufferHeightKey as String: H])
    w.add(i); w.startWriting(); w.startSession(atSourceTime: .zero)
    let q = VNGeneratePersonSegmentationRequest(); q.qualityLevel = .accurate; q.outputPixelFormat = kCVPixelFormatType_OneComponent8
    let h = VNSequenceRequestHandler()
    var picture: CIImage? = nil, n = 0
    while let b = cam.copyNextSampleBuffer(), let p = CMSampleBufferGetImageBuffer(b) {
      let t = b.presentationTimeStamp.seconds - from; if t < 0 { continue }; if t > to - from { break }
      let me = CIImage(cvPixelBuffer: p), wet = ease(t, WATER), side = ease(t, ASIDE)
      var result = me
      if room {
        let z = still[min(n, still.count - 1)], s = z[0]                                   // size, right, down: how this picture lies on the middle one
        result = me.transformed(by: CGAffineTransform(a: 1 / s, b: 0, c: 0, d: 1 / s, tx: W / 2 - (W / 2 + z[1]) / s, ty: H / 2 - (H / 2 - z[2]) / s))
          .applyingFilter("CIExposureAdjust", parameters: ["inputEV": brighter])
          .transformed(by: CGAffineTransform(translationX: right, y: 0).concatenating(CGAffineTransform(a: closer, b: 0, c: 0, d: closer, tx: W / 2 * (1 - closer), ty: -down)))
      } else if alone {
        if let s = slide.copyNextSampleBuffer(), let sp = CMSampleBufferGetImageBuffer(s) { picture = CIImage(cvPixelBuffer: sp) }
        let m = tidy(try mask(p, q, h))
        let lit = (other ? me : unlit(me, m)).applyingFilter("CIExposureAdjust", parameters: ["inputEV": brighter])     // the face was a little dark
        result = lit.applyingFilter("CIBlendWithMask", parameters: ["inputBackgroundImage": CIImage(color: .clear).cropped(to: frame), "inputMaskImage": m])
          .transformed(by: CGAffineTransform(translationX: right, y: 0).concatenating(CGAffineTransform(a: closer, b: 0, c: 0, d: closer, tx: W / 2 * (1 - closer), ty: -down))).composited(over: picture!)   // sat a little left of the middle
      } else if wet > 0 {
        let m = try mask(p, q, h), edge = -300 + wet * (W + 300)
        let wipe = CIFilter(name: "CILinearGradient", parameters: ["inputPoint0": CIVector(x: edge, y: 0), "inputPoint1": CIVector(x: edge + 300, y: 0), "inputColor0": CIColor.white, "inputColor1": CIColor.black])!.outputImage!.cropped(to: frame)
        var back = water.applyingFilter("CIBlendWithMask", parameters: ["inputBackgroundImage": me, "inputMaskImage": wipe])
        if side > 0 {
          for _ in 0..<5 { if let s = slide.copyNextSampleBuffer(), let sp = CMSampleBufferGetImageBuffer(s) { picture = CIImage(cvPixelBuffer: sp) } }
          let put = CGAffineTransform(translationX: 48 - (1 - side) * 160, y: 200).scaledBy(x: 0.69, y: 0.69)
          let clear = CIImage(color: .clear).cropped(to: frame)
          let shown = picture!.applyingFilter("CIBlendWithMask", parameters: ["inputBackgroundImage": clear, "inputMaskImage": card]).transformed(by: put)
          back = shown.applyingFilter("CIColorMatrix", parameters: ["inputAVector": CIVector(x: 0, y: 0, z: 0, w: side)]).composited(over: back)
        }
        let k = 1 - 0.42 * side, move = CGAffineTransform(translationX: 1118 * side, y: 0).scaledBy(x: k, y: k)
        let person = me.applyingFilter("CIBlendWithMask", parameters: ["inputBackgroundImage": CIImage(color: .clear).cropped(to: frame), "inputMaskImage": m]).transformed(by: move)
        result = person.composited(over: back)
      }
      while !i.isReadyForMoreMediaData { try await Task.sleep(nanoseconds: 2_000_000) }
      var o: CVPixelBuffer?; CVPixelBufferPoolCreatePixelBuffer(nil, ad.pixelBufferPool!, &o)
      ctx.render(result.cropped(to: frame), to: o!, bounds: frame, colorSpace: rgb); ad.append(o!, withPresentationTime: CMTime(seconds: t, preferredTimescale: 30000)); n += 1
    }
    i.markAsFinished(); await w.finishWriting(); print("pictures", n, w.status == .completed ? "ok" : "\(String(describing: w.error))")
    let mix = AVMutableComposition(), v = AVURLAsset(url: silent), s = AVURLAsset(url: URL(fileURLWithPath: a[3]))
    for (asset, type) in [(v, AVMediaType.video), (s, .audio)] {
      let track = try await asset.loadTracks(withMediaType: type)[0], range = try await track.load(.timeRange)
      try mix.addMutableTrack(withMediaType: type, preferredTrackID: kCMPersistentTrackID_Invalid)!.insertTimeRange(range, of: track, at: .zero)
    }
    try await AVAssetExportSession(asset: mix, presetName: AVAssetExportPresetPassthrough)!.export(to: out, as: .mp4)
    try FileManager.default.removeItem(at: silent); print("saved", out.path)
  } catch { print("failed:", error) }
  done.signal()
}
done.wait()
