// Question: how does the film look as one file, for example on a phone?
// Films our own pages with the Mac's web view and joins them with the owner's voice and filmed opening. The YouTube clips are NOT in it (nothing is taken from there): a card marks their place.
// Needs the "documentary-replay" server on port 8018. Everything stays on this Mac, in data/film/phone.
//   swiftc -O scripts/analysis/documentary_phone.swift -o data/film/phone_maker
//   data/film/phone_maker title                 0a, filmed while it plays (silent)
//   data/film/phone_maker chapter 0             one chapter with a voice, frame by frame; 0, 1, 2, 3 can run at the same time
//   data/film/phone_maker join small            the same under 30 MB, the most that can be sent to the phone
//   data/film/phone_maker join                  all parts and the sound -> data/film/phone/something-fishy_so_far.mp4
import AVFoundation
import WebKit

let OUT = "data/film/phone", POST = "docs/post", W = 1280, H = 720, FPS = 25.0, REST = 0.9, CARD = 3.5
let args = CommandLine.arguments
func url(_ p: String) -> URL { URL(fileURLWithPath: p) }
func fail(_ s: String) -> Never { print("stopped: \(s)"); exit(1) }

final class Writer {
    let w: AVAssetWriter, input: AVAssetWriterInput, a: AVAssetWriterInputPixelBufferAdaptor
    init(_ path: String) throws {
        try? FileManager.default.removeItem(at: url(path))
        w = try AVAssetWriter(outputURL: url(path), fileType: .mp4)
        input = AVAssetWriterInput(mediaType: .video, outputSettings: [AVVideoCodecKey: AVVideoCodecType.h264, AVVideoWidthKey: W, AVVideoHeightKey: H, AVVideoCompressionPropertiesKey: [AVVideoAverageBitRateKey: 5_000_000]])
        a = AVAssetWriterInputPixelBufferAdaptor(assetWriterInput: input, sourcePixelBufferAttributes: [kCVPixelBufferPixelFormatTypeKey as String: kCVPixelFormatType_32BGRA, kCVPixelBufferWidthKey as String: W, kCVPixelBufferHeightKey as String: H])
        w.add(input); w.startWriting(); w.startSession(atSourceTime: .zero)
    }
    func add(_ t: Double, _ draw: (CGContext) -> Void) async {
        while !input.isReadyForMoreMediaData { try? await Task.sleep(nanoseconds: 2_000_000) }
        var b: CVPixelBuffer?; CVPixelBufferPoolCreatePixelBuffer(nil, a.pixelBufferPool!, &b); let p = b!
        CVPixelBufferLockBaseAddress(p, [])
        let c = CGContext(data: CVPixelBufferGetBaseAddress(p), width: W, height: H, bitsPerComponent: 8, bytesPerRow: CVPixelBufferGetBytesPerRow(p), space: CGColorSpace(name: CGColorSpace.sRGB)!, bitmapInfo: CGImageAlphaInfo.premultipliedFirst.rawValue | CGBitmapInfo.byteOrder32Little.rawValue)!
        c.interpolationQuality = .high; draw(c); CVPixelBufferUnlockBaseAddress(p, [])
        if !a.append(p, withPresentationTime: CMTime(seconds: t, preferredTimescale: 600)) { fail("\(String(describing: w.error))") }
    }
    func end(_ t: Double) async { input.markAsFinished(); w.endSession(atSourceTime: CMTime(seconds: t, preferredTimescale: 600)); await w.finishWriting() }
}

@MainActor final class Page {
    let v: WKWebView, window: NSWindow
    init(_ address: String) {
        let c = WKWebViewConfiguration(); c.mediaTypesRequiringUserActionForPlayback = []; c.websiteDataStore = .nonPersistent()
        // the pages run without being on the screen, where animation frames would stop
        c.userContentController.addUserScript(WKUserScript(source: "window.requestAnimationFrame = f => setTimeout(() => f(performance.now()), 16);", injectionTime: .atDocumentStart, forMainFrameOnly: true))
        v = WKWebView(frame: NSRect(x: 0, y: 0, width: W, height: H), configuration: c)
        window = NSWindow(contentRect: NSRect(x: -5000, y: 0, width: W, height: H), styleMask: .borderless, backing: .buffered, defer: false)
        window.contentView = v; window.orderBack(nil)
        v.load(URLRequest(url: URL(string: "http://localhost:8018/" + address)!))
    }
    func js(_ s: String) async -> Any? {
        do { return try await v.callAsyncJavaScript(s, contentWorld: .page) } catch { fail("\(s.prefix(80)): \(error)") }
    }
    func shot() async -> CGImage {
        let c = WKSnapshotConfiguration(); c.afterScreenUpdates = false
        guard let i = try? await v.takeSnapshot(configuration: c), let g = i.cgImage(forProposedRect: nil, context: nil, hints: nil) else { fail("no picture of the page") }
        return g
    }
}
let all = CGRect(x: 0, y: 0, width: W, height: H)

@MainActor func title() async throws {
    let p = Page("documentary_intro.html?opening&title")
    try await Task.sleep(nanoseconds: 5_000_000_000)
    guard await p.js("return voice.duration > 40") as? Bool == true else { fail("0a is not loaded") }
    _ = await p.js("voice.muted = true; window.T0 = performance.now(); start();")
    let w = try Writer("\(OUT)/title.mp4"); var last = -1.0, begins = 0.0, n = 0
    while true {
        // fades stand still in a window that is not on the screen, so they are moved forward by hand
        let r = await p.js("const now = performance.now(); for (const a of document.getAnimations()) { a.began ??= now; const e = a.effect.getComputedTiming().endTime; a.pause(); now - a.began >= e ? a.finish() : a.currentTime = now - a.began; } return [(performance.now() - T0) / 1000, voice.currentTime, voice.paused ? 1 : 0, $('black').style.background ? 1 : 0]") as! [Double]
        let g = await p.shot()
        if r[1] > 5 && r[1] < 40 && r[2] == 0 { begins = r[0] - r[1] }
        if r[0] > last + 0.01 { await w.add(max(0, r[0]), { $0.draw(g, in: all) }); last = r[0]; n += 1 }
        if r[3] == 1 { break }
        if r[0] > 80 { fail("0a did not end") }
    }
    await w.end(last + 0.05)
    try "\(begins)".write(toFile: "\(OUT)/title_voice_begins.txt", atomically: true, encoding: .utf8)
    print("title: \(String(format: "%.1f", last)) s, \(Int(Double(n) / last)) pictures a second, the voice begins at \(String(format: "%.2f", begins))")
}

@MainActor func chapter(_ k: Int) async throws {
    let p = Page("documentary_film.html?voice&all")
    try await Task.sleep(nanoseconds: 4_000_000_000)
    guard let file = await p.js("return Object.values(VOICE)[\(k)].file") as? String else { fail("no chapter \(k)") }
    let length = try await AVURLAsset(url: url("\(POST)/\(file)")).load(.duration).seconds + REST, frames = Int(length * FPS)
    _ = await p.js("window.requestAnimationFrame = () => 0; talk = VOICE[CHAIN[\(k)]]; first = LIST.findIndex(p => p.name === CHAIN[\(k)]); S.n = first; S.fade = 1; begun = true; NOW = \(k * 100);")
    try await Task.sleep(nanoseconds: 200_000_000)
    let w = try Writer("\(OUT)/chapter_\(k).mp4")
    for i in 0..<frames {
        let t = Double(i) / FPS
        let s = await p.js("NOW += \(1 / FPS); S.fade = Math.max(0, S.fade - \(2.5 / FPS)); along(\(t)); draw(); return C.toDataURL('image/jpeg', 0.95).slice(23)") as! String
        guard let d = Data(base64Encoded: s), let g = NSBitmapImageRep(data: d)?.cgImage else { fail("picture \(i)") }
        await w.add(t, { $0.draw(g, in: all) })
    }
    await w.end(Double(frames) / FPS); print("chapter \(k), \(file): \(frames) pictures, \(String(format: "%.1f", length)) s")
}

func samples(_ path: String) throws -> [Int16] {                           // 48,000 a second, one channel
    let wav = "\(OUT)/piece.wav", p = Process(); p.executableURL = url("/usr/bin/afconvert"); p.arguments = ["-f", "WAVE", "-d", "LEI16@48000", "-c", "1", path, wav]; try p.run(); p.waitUntilExit()
    let f = try AVAudioFile(forReading: url(wav), commonFormat: .pcmFormatInt16, interleaved: true), b = AVAudioPCMBuffer(pcmFormat: f.processingFormat, frameCapacity: AVAudioFrameCount(f.length))!
    try f.read(into: b); return Array(UnsafeBufferPointer(start: b.int16ChannelData![0], count: Int(b.frameLength)))
}

@MainActor func join() async throws {
    let w = try Writer("\(OUT)/card.mp4")
    for i in 0..<Int(CARD * FPS) { await w.add(Double(i) / FPS) { c in
        c.setFillColor(CGColor(gray: 0, alpha: 1)); c.fill(all)
        for (s, size, y, g) in [("The 20 clips play here", 46.0, 370.0, 0.95), ("43 seconds from YouTube, only in the version on the Mac", 24.0, 318.0, 0.6)] {
            let line = CTLineCreateWithAttributedString(NSAttributedString(string: s, attributes: [.font: NSFont(name: "Avenir Next", size: size)!, .foregroundColor: NSColor(white: g, alpha: 1)]))
            c.textPosition = CGPoint(x: (Double(W) - CTLineGetTypographicBounds(line, nil, nil, nil)) / 2, y: y); CTLineDraw(line, c)
        } } }
    await w.end(CARD)
    let m = AVMutableComposition(), pic = m.addMutableTrack(withMediaType: .video, preferredTrackID: kCMPersistentTrackID_Invalid)!, snd = m.addMutableTrack(withMediaType: .audio, preferredTrackID: kCMPersistentTrackID_Invalid)!
    let layer = AVMutableVideoCompositionLayerInstruction(assetTrack: pic); var at = CMTime.zero, kept: [AVURLAsset] = []       // a track is gone as soon as nobody holds its file
    var voice: [Int16] = []                                                // one sound with real silence in it: some players skip the gaps between pieces, and the voice would run ahead
    func put(_ video: String, _ sound: String?, _ begins: Double = 0) async throws {
        let v = AVURLAsset(url: url(video)), t = try await v.loadTracks(withMediaType: .video)[0], r = try await t.load(.timeRange), size = try await t.load(.naturalSize)
        try pic.insertTimeRange(r, of: t, at: at); layer.setTransform(CGAffineTransform(scaleX: Double(W) / size.width, y: Double(H) / size.height), at: at)
        kept.append(v); let end = Int(((at + r.duration).seconds * 48000).rounded())
        voice += [Int16](repeating: 0, count: Int((at.seconds + begins) * 48000) - voice.count); if let sound { voice += try samples(sound) }
        voice = Array(voice.prefix(end)); voice += [Int16](repeating: 0, count: end - voice.count)
        print(String(format: "%6.1f s  %@", at.seconds, video)); at = at + r.duration
    }
    try await put("documentary/video/opening.mp4", "documentary/video/opening.mp4"); try await put("\(OUT)/card.mp4", nil)
    try await put("\(OUT)/title.mp4", "\(POST)/documentary_0a.m4a", Double(try String(contentsOfFile: "\(OUT)/title_voice_begins.txt", encoding: .utf8))!)
    for (k, f) in ["0b", "1", "2", "3"].enumerated() { try await put("\(OUT)/chapter_\(k).mp4", "\(POST)/documentary_\(f).m4a") }
    do { let q = AVAudioFormat(commonFormat: .pcmFormatInt16, sampleRate: 48000, channels: 1, interleaved: true)!, f = try AVAudioFile(forWriting: url("\(OUT)/voice.wav"), settings: q.settings, commonFormat: .pcmFormatInt16, interleaved: true), b = AVAudioPCMBuffer(pcmFormat: q, frameCapacity: AVAudioFrameCount(voice.count))!
        b.frameLength = b.frameCapacity; voice.withUnsafeBufferPointer { b.int16ChannelData![0].update(from: $0.baseAddress!, count: voice.count) }; try f.write(from: b) }
    let s = AVURLAsset(url: url("\(OUT)/voice.wav")), a = try await s.loadTracks(withMediaType: .audio)[0]; try snd.insertTimeRange(try await a.load(.timeRange), of: a, at: .zero)
    let whole = AVMutableVideoCompositionInstruction(); whole.timeRange = CMTimeRange(start: .zero, duration: at); whole.layerInstructions = [layer]
    let c = AVMutableVideoComposition(); c.instructions = [whole]; c.renderSize = CGSize(width: W, height: H); c.frameDuration = CMTime(value: 1, timescale: 25)
    let file = "\(OUT)/something-fishy_so_far\(args.contains("small") ? "_phone" : "").mp4"; try? FileManager.default.removeItem(atPath: file)
    let e = AVAssetExportSession(asset: m, presetName: AVAssetExportPreset1280x720)!; e.videoComposition = c; e.outputURL = url(file); e.outputFileType = .mp4; e.shouldOptimizeForNetworkUse = true; if args.contains("small") { e.fileLengthLimit = 27_000_000 }
    await e.export(); if e.status != .completed { fail("\(String(describing: e.error))") }
    print(String(format: "%.1f s, %.0f MB, %@", at.seconds, Double((try FileManager.default.attributesOfItem(atPath: file)[.size] as! Int)) / 1e6, file))
}

try FileManager.default.createDirectory(atPath: OUT, withIntermediateDirectories: true)
let app = NSApplication.shared; app.setActivationPolicy(.accessory)
Task { @MainActor in
    do {
        switch args.dropFirst().first { case "title": try await title(); case "chapter": try await chapter(Int(args[2])!); case "join": try await join(); default: fail("title, chapter N or join") }
        exit(0)
    } catch { fail("\(error)") }
}
app.run()
