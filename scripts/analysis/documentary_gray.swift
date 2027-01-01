// Writes a stretch of a video as small grey pictures (960 x 540, one byte a point, one after the other), for documentary_still.py. First line on the screen: how many, and the seconds of the first and last.
//   swiftc -O scripts/analysis/documentary_gray.swift -o data/film/gray
//   data/film/gray VIDEO FROM TO OUT.raw
import AVFoundation

let a = CommandLine.arguments, W = 960, H = 540, from = Double(a[2])!, to = Double(a[3])!, done = DispatchSemaphore(value: 0)
Task {
    do {
        let s = AVURLAsset(url: URL(fileURLWithPath: a[1])), t = try await s.loadTracks(withMediaType: .video)[0], r = try AVAssetReader(asset: s)
        r.timeRange = CMTimeRange(start: CMTime(seconds: from, preferredTimescale: 30000), duration: .positiveInfinity)      // the same pictures as documentary_camera.swift
        let o = AVAssetReaderTrackOutput(track: t, outputSettings: [kCVPixelBufferPixelFormatTypeKey as String: kCVPixelFormatType_420YpCbCr8BiPlanarFullRange, kCVPixelBufferWidthKey as String: W, kCVPixelBufferHeightKey as String: H])
        r.add(o); r.startReading(); var out = Data(), times = [Double]()
        while let b = o.copyNextSampleBuffer(), let p = CMSampleBufferGetImageBuffer(b) {
            let at = b.presentationTimeStamp.seconds - from; if at < 0 { continue }; if at > to - from { break }
            CVPixelBufferLockBaseAddress(p, .readOnly); let base = CVPixelBufferGetBaseAddressOfPlane(p, 0)!, row = CVPixelBufferGetBytesPerRowOfPlane(p, 0)
            for y in 0..<H { out.append(base.advanced(by: y * row).assumingMemoryBound(to: UInt8.self), count: W) }
            CVPixelBufferUnlockBaseAddress(p, .readOnly); times.append(at)
        }
        r.cancelReading(); try out.write(to: URL(fileURLWithPath: a[4])); let size = try await t.load(.naturalSize)
        print(times.count, times.first ?? 0, times.last ?? 0, "camera picture \(Int(size.width)) x \(Int(size.height))")
    } catch { print("failed:", error) }
    done.signal()
}
done.wait()
