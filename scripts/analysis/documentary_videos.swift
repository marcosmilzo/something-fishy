// Can the film's slides be saved as video files, without a screen recording? One file per slide, exactly as in docs/post/documentary_film.html.
//
//   mkdir -p data/film && swiftc -O scripts/analysis/documentary_videos.swift -o data/film/make_videos      # once
//   data/film/make_videos docs/post/documentary_film.html data/film 0 1 10                                   # one video: the last number is the slide, 10 = the heartbeat ("One real game")
//   for k in 0 1 2; do data/film/make_videos docs/post/documentary_film.html data/film $k 3 & done; wait     # all slides, three at a time
//
// The owner keeps the animated slides for the film (30 December 2026); this stays for when a single video is wanted.
// 1920 x 1080, 30 pictures a second, H.264, no sound. At every step where the slide waits for the speaker, the video holds for HOLD seconds while the water keeps
// moving: cut it shorter or longer to fit the voice. Every frame is drawn on purpose, not filmed, so nothing stutters. Uses only macOS; no network.
import AppKit
import AVFoundation
import WebKit

let FPS = 30, HOLD = 3.0, BATCH = 10
let args = CommandLine.arguments
precondition(args.count >= 5, "page folder part parts [slide]")
let part = Int(args[3])!, parts = Int(args[4])!
let page = URL(fileURLWithPath: args[1]), folder = URL(fileURLWithPath: args[2]), only = args.count > 5 ? Int(args[5]) : nil

let setup = """
S.line = true; S.playing = false;
window.plan = n => { const p = LIST[n], out = []; let t = 0;                                       // the time inside the slide, frame by frame, with the waits
  for (const stop of [...new Set(p.stops)].sort((a, b) => a - b)) { while (t < stop - 1e-6) { out.push(t); t += 1 / \(FPS); } t = stop; for (let i = 0; i < \(HOLD) * \(FPS); i++) out.push(stop); }
  return out; };
window.begin = n => { S.n = n; S.t = 0; S.playing = false; S.fade = 1; S.at = LIST[n].chapter + LIST[n].i / LIST[n].of; window.todo = plan(n); return todo.length; };
window.frames = (from, count) => todo.slice(from, from + count).map(t => { S.t = t; NOW += 1 / \(FPS); S.fade = Math.max(0, S.fade - 2.5 / \(FPS)); draw(); return C.toDataURL("image/jpeg", 0.95).slice(23); });
await Promise.all([...ONE.ready, ...TWO.ready].map(p => p.decode().catch(() => {})));
return LIST.map(p => p.name);
"""

func film(_ web: WKWebView, _ n: Int, _ name: String) async throws {
    let slug = name.lowercased().replacingOccurrences(of: "%", with: " percent").components(separatedBy: CharacterSet.alphanumerics.inverted).filter { !$0.isEmpty }.joined(separator: "_")
    let file = folder.appendingPathComponent(String(format: "%02d_", n + 1) + slug + ".mp4")
    try? FileManager.default.removeItem(at: file)
    let writer = try AVAssetWriter(outputURL: file, fileType: .mp4)
    let input = AVAssetWriterInput(mediaType: .video, outputSettings: [AVVideoCodecKey: AVVideoCodecType.h264, AVVideoWidthKey: 1920, AVVideoHeightKey: 1080,
        AVVideoColorPropertiesKey: [AVVideoColorPrimariesKey: AVVideoColorPrimaries_ITU_R_709_2, AVVideoTransferFunctionKey: AVVideoTransferFunction_ITU_R_709_2, AVVideoYCbCrMatrixKey: AVVideoYCbCrMatrix_ITU_R_709_2],
        AVVideoCompressionPropertiesKey: [AVVideoAverageBitRateKey: 12_000_000, AVVideoProfileLevelKey: AVVideoProfileLevelH264HighAutoLevel]])
    let adaptor = AVAssetWriterInputPixelBufferAdaptor(assetWriterInput: input, sourcePixelBufferAttributes: [kCVPixelBufferPixelFormatTypeKey as String: kCVPixelFormatType_32BGRA, kCVPixelBufferWidthKey as String: 1920, kCVPixelBufferHeightKey as String: 1080])
    writer.add(input); guard writer.startWriting() else { throw writer.error! }; writer.startSession(atSourceTime: .zero)
    let total = try await web.callAsyncJavaScript("return begin(n)", arguments: ["n": n], contentWorld: .page) as! Int
    var i = 0
    while i < total {
        let some = try await web.callAsyncJavaScript("return frames(from, count)", arguments: ["from": i, "count": BATCH], contentWorld: .page) as! [String]
        for one in some {
            while !input.isReadyForMoreMediaData { try await Task.sleep(nanoseconds: 2_000_000) }
            autoreleasepool {
                var buffer: CVPixelBuffer?
                CVPixelBufferPoolCreatePixelBuffer(nil, adaptor.pixelBufferPool!, &buffer)
                let source = CGImageSourceCreateWithData(Data(base64Encoded: one)! as CFData, nil)!, image = CGImageSourceCreateImageAtIndex(source, 0, nil)!
                CVPixelBufferLockBaseAddress(buffer!, [])
                let g = CGContext(data: CVPixelBufferGetBaseAddress(buffer!), width: 1920, height: 1080, bitsPerComponent: 8, bytesPerRow: CVPixelBufferGetBytesPerRow(buffer!), space: image.colorSpace!,
                                  bitmapInfo: CGImageAlphaInfo.noneSkipFirst.rawValue | CGBitmapInfo.byteOrder32Little.rawValue)!
                g.draw(image, in: CGRect(x: 0, y: 0, width: 1920, height: 1080))
                CVPixelBufferUnlockBaseAddress(buffer!, [])
                precondition(adaptor.append(buffer!, withPresentationTime: CMTime(value: CMTimeValue(i), timescale: CMTimeScale(FPS))), "\(writer.error as Any)")
            }
            i += 1
        }
    }
    input.markAsFinished(); await writer.finishWriting()
    guard writer.status == .completed else { throw writer.error! }
    print("\(file.lastPathComponent)  \(String(format: "%.1f", Double(total) / Double(FPS))) s")
}

final class Loaded: NSObject, WKNavigationDelegate {
    func webView(_ web: WKWebView, didFinish navigation: WKNavigation!) {
        Task { @MainActor in
            do {
                let names = try await web.callAsyncJavaScript(setup, arguments: [:], contentWorld: .page) as! [String]
                for (n, name) in names.enumerated() where only.map({ $0 == n + 1 }) ?? (n % parts == part) { try await film(web, n, name) }
                exit(0)
            } catch { print("failed: \(error)"); exit(1) }
        }
    }
}

setvbuf(stdout, nil, _IOLBF, 0)
let app = NSApplication.shared; app.setActivationPolicy(.prohibited)
let config = WKWebViewConfiguration()
config.userContentController.addUserScript(WKUserScript(source: "window.requestAnimationFrame = () => 0;", injectionTime: .atDocumentStart, forMainFrameOnly: true))   // the page's own clock stands still
let web = WKWebView(frame: NSRect(x: 0, y: 0, width: 1920, height: 1080), configuration: config), loaded = Loaded()
web.navigationDelegate = loaded
web.loadFileURL(page, allowingReadAccessTo: page.deletingLastPathComponent())
app.run()
