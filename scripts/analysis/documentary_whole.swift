// Question: what does the entire film look like as one Full HD video with sound?
// Draws our own pages picture by picture (30 a second, nothing is filmed in real time, so nothing stutters) and joins them with the owner's three pieces and the clips they recorded from the screen.
// For the owner's preview: the clips need the creators' permission before anything is published. Everything stays on this Mac, in data/film/whole.
// Needs the "documentary-replay" server on port 8018, documentary_pieces.sh (room) and documentary_clips_cut.swift.
//   swiftc -O scripts/analysis/documentary_whole.swift -o data/film/whole_maker
//   data/film/whole_maker title          the title with chapter 0a
//   data/film/whole_maker chapter 11     one chapter by its name (0b, 1 ... 13, credits); several can run at the same time
//   data/film/whole_maker join           -> documentary/video/something-fishy.mp4, and prints at which second each part begins
// scripts/analysis/documentary_whole.sh does all of it, three at a time.
import AVFoundation
import WebKit

let OUT = "data/film/whole", POST = "docs/post", VIDEO = "documentary/video", W = 1920, H = 1080, FPS = 30, REST = 0.9, DARK = 1.2, BATCH = 10
// The voice stops before the lines the owner now says on camera (seconds in the finished voice, inside a silence). The credits are there at once, silent, and end with a fade.
let STOP = ["11": 64.55, "13": 88.05], TAIL = ["11": 0.0, "13": 0.0, "credits": 0.0]
let CHAPTERS = ["0b", "1", "2", "3", "4", "5", "7", "8", "10", "11", "12", "13", "credits"]
let args = CommandLine.arguments, all = CGRect(x: 0, y: 0, width: W, height: H)
func url(_ p: String) -> URL { URL(fileURLWithPath: p) }
func fail(_ s: String) -> Never { print("stopped: \(s)"); exit(1) }
func voice(_ c: String) -> String { "\(POST)/documentary_voice/\(c).m4a" }
func seconds(_ path: String) async throws -> Double { try await AVURLAsset(url: url(path)).load(.duration).seconds }

final class Writer {
    let w: AVAssetWriter, input: AVAssetWriterInput, a: AVAssetWriterInputPixelBufferAdaptor, path: String
    var n = 0
    init(_ path: String) throws {
        self.path = path; try? FileManager.default.removeItem(at: url(path + ".part"))
        w = try AVAssetWriter(outputURL: url(path + ".part"), fileType: .mp4)
        input = AVAssetWriterInput(mediaType: .video, outputSettings: [AVVideoCodecKey: AVVideoCodecType.h264, AVVideoWidthKey: W, AVVideoHeightKey: H,
            AVVideoColorPropertiesKey: [AVVideoColorPrimariesKey: AVVideoColorPrimaries_ITU_R_709_2, AVVideoTransferFunctionKey: AVVideoTransferFunction_ITU_R_709_2, AVVideoYCbCrMatrixKey: AVVideoYCbCrMatrix_ITU_R_709_2],
            AVVideoCompressionPropertiesKey: [AVVideoAverageBitRateKey: 14_000_000, AVVideoProfileLevelKey: AVVideoProfileLevelH264HighAutoLevel]])
        a = AVAssetWriterInputPixelBufferAdaptor(assetWriterInput: input, sourcePixelBufferAttributes: [kCVPixelBufferPixelFormatTypeKey as String: kCVPixelFormatType_32BGRA, kCVPixelBufferWidthKey as String: W, kCVPixelBufferHeightKey as String: H])
        w.add(input); w.startWriting(); w.startSession(atSourceTime: .zero)
    }
    func add(_ image: CGImage?) async {                                     // nil = black
        while !input.isReadyForMoreMediaData { try? await Task.sleep(nanoseconds: 1_000_000) }
        autoreleasepool {
            var b: CVPixelBuffer?; CVPixelBufferPoolCreatePixelBuffer(nil, a.pixelBufferPool!, &b); let p = b!
            CVPixelBufferLockBaseAddress(p, [])
            let c = CGContext(data: CVPixelBufferGetBaseAddress(p), width: W, height: H, bitsPerComponent: 8, bytesPerRow: CVPixelBufferGetBytesPerRow(p), space: CGColorSpace(name: CGColorSpace.sRGB)!, bitmapInfo: CGImageAlphaInfo.noneSkipFirst.rawValue | CGBitmapInfo.byteOrder32Little.rawValue)!
            c.interpolationQuality = .high; c.setFillColor(CGColor(gray: 0, alpha: 1)); c.fill(all); if let image { c.draw(image, in: all) }
            CVPixelBufferUnlockBaseAddress(p, [])
            if !a.append(p, withPresentationTime: CMTime(value: CMTimeValue(n), timescale: CMTimeScale(FPS))) { fail("\(String(describing: w.error))") }
        }
        n += 1
    }
    func end() async throws {
        input.markAsFinished(); w.endSession(atSourceTime: CMTime(value: CMTimeValue(n), timescale: CMTimeScale(FPS))); await w.finishWriting()
        if w.status != .completed { fail("\(String(describing: w.error))") }
        try? FileManager.default.removeItem(at: url(path)); try FileManager.default.moveItem(at: url(path + ".part"), to: url(path))
    }
}

// The title is made of moving text on a page with its own clock. Here the clock only moves when a picture has been taken: time, waiting, fades and the voice's second all follow V.
let CLOCK = """
{ let V = 0, id = 0, Q = [], R = []; const real = window.setTimeout.bind(window);
  performance.now = () => V;
  window.setTimeout = (f, ms = 0) => { Q.push({ id: ++id, at: V + ms, f }); return id; };
  window.clearTimeout = k => { Q = Q.filter(q => q.id !== k); };
  window.requestAnimationFrame = f => { R.push(f); return 0; };
  window.Audio = class { constructor() { this.paused = true; this.base = 0; this.duration = LENGTH; }
    get currentTime() { return this.paused ? this.base : this.base + (V - this.since) / 1000; } set currentTime(t) { this.base = t; this.since = V; }
    get ended() { return this.currentTime >= this.duration; } play() { this.since = V; this.paused = false; window.SAID = V; return Promise.resolve(); } pause() { this.base = this.currentTime; this.paused = true; } };
  window.tick = async ms => { const to = V + ms;
    for (;;) { const q = Q.filter(q => q.at <= to).sort((a, b) => a.at - b.at)[0]; if (!q) break; Q.splice(Q.indexOf(q), 1); V = Math.max(V, q.at); q.f(); await new Promise(r => real(r, 0)); }
    V = to; const now = R; R = []; now.forEach(f => f(V)); await new Promise(r => real(r, 0));
    for (const a of document.getAnimations()) { a.begin ??= V; a.pause(); V - a.begin >= a.effect.getComputedTiming().endTime ? a.finish() : a.currentTime = V - a.begin; } };
}
"""

@MainActor final class Page {
    let v: WKWebView, window: NSWindow
    init(_ address: String, _ script: String) {
        let c = WKWebViewConfiguration(); c.websiteDataStore = .nonPersistent(); c.mediaTypesRequiringUserActionForPlayback = .all
        c.userContentController.addUserScript(WKUserScript(source: script, injectionTime: .atDocumentStart, forMainFrameOnly: true))
        v = WKWebView(frame: NSRect(x: 0, y: 0, width: W, height: H), configuration: c)
        window = NSWindow(contentRect: NSRect(x: -9000, y: 0, width: W, height: H), styleMask: .borderless, backing: .buffered, defer: false)
        window.contentView = v; window.orderBack(nil)
        v.load(URLRequest(url: URL(string: "http://localhost:8018/" + address)!))
    }
    func js(_ s: String) async -> Any? {
        do { return try await v.callAsyncJavaScript(s, contentWorld: .page) } catch { fail("\(s.prefix(80)): \(error)") }
    }
    func shot() async -> CGImage {
        let c = WKSnapshotConfiguration(); c.afterScreenUpdates = true
        do { let i = try await v.takeSnapshot(configuration: c); if let g = i.cgImage(forProposedRect: nil, context: nil, hints: nil) { return g } } catch { fail("no picture of the page: \(error)") }
        fail("no picture of the page")
    }
}

@MainActor func title() async throws {
    let length = try await seconds(voice("0a")), p = Page("documentary_intro.html?opening&title", CLOCK.replacingOccurrences(of: "LENGTH", with: "\(length)"))
    try await Task.sleep(nanoseconds: 4_000_000_000)
    _ = await p.js("await Promise.all([...document.images].map(i => i.decode())); await document.fonts.ready; start(); return 1")
    let w = try Writer("\(OUT)/title.mp4")
    for _ in 0..<Int(DARK * Double(FPS)) { await w.add(nil) }
    while true {
        let over = await p.js("await tick(\(1000.0 / Double(FPS))); return $('black').style.background ? 1 : 0") as! Int
        if over == 1 { break }
        await w.add(await p.shot())
        if w.n > 70 * FPS { fail("0a did not end") }
    }
    let said = DARK + (await p.js("return SAID / 1000") as! Double)
    try await w.end(); try "\(said)".write(toFile: "\(OUT)/title_voice_begins.txt", atomically: true, encoding: .utf8)
    print(String(format: "title: %.1f s, the voice begins at %.2f and lasts %.1f", Double(w.n) / Double(FPS), said, length))
}

@MainActor func chapter(_ c: String) async throws {
    let p = Page("documentary_film.html?voice&all", "window.requestAnimationFrame = () => 0;")
    try await Task.sleep(nanoseconds: 3_000_000_000)
    guard let k = await p.js("await Promise.all([...ONE.ready, ...TWO.ready].map(p => p.decode().catch(() => {}))); await document.fonts.ready; return Object.values(VOICE).findIndex(v => v.file === 'documentary_voice/\(c).m4a')") as? Int, k >= 0 else { fail("no chapter \(c)") }
    let length = try await (STOP[c] != nil ? STOP[c]! : seconds(voice(c))) + (TAIL[c] ?? REST), total = Int((length * Double(FPS)).rounded())
    _ = await p.js("talk = VOICE[CHAIN[\(k)]]; first = LIST.findIndex(p => p.name === CHAIN[\(k)]); S.n = first; S.fade = \(c == "credits" ? 0 : 1); begun = true; NOW = \(k * 100); return 1")
    let w = try Writer("\(OUT)/chapter_\(c).mp4")
    while w.n < total {
        let some = await p.js("const out = []; for (let i = \(w.n); i < \(min(total, w.n + BATCH)); i++) { NOW += 1 / \(FPS); S.fade = Math.max(0, S.fade - 2.5 / \(FPS)); along(i / \(FPS)); draw(); out.push(C.toDataURL('image/jpeg', 0.95).slice(23)); } return out") as! [String]
        for s in some {
            guard let d = Data(base64Encoded: s), let source = CGImageSourceCreateWithData(d as CFData, nil), let g = CGImageSourceCreateImageAtIndex(source, 0, nil) else { fail("picture \(w.n)") }
            await w.add(g)
        }
    }
    try await w.end(); print(String(format: "chapter %@: %.1f s", c, Double(total) / Double(FPS)))
}

func sound(_ path: String, _ upTo: Double?) throws -> [[Float]] {              // left and right, 48,000 a second
    let wav = "\(OUT)/piece.wav", p = Process(); p.executableURL = url("/usr/bin/afconvert"); p.arguments = ["-f", "WAVE", "-d", "LEF32@48000", path, wav]; try p.run(); p.waitUntilExit()
    if p.terminationStatus != 0 { fail("no sound in \(path)") }
    let f = try AVAudioFile(forReading: url(wav)), b = AVAudioPCMBuffer(pcmFormat: f.processingFormat, frameCapacity: AVAudioFrameCount(f.length))!
    try f.read(into: b); var x = [0, min(1, Int(b.format.channelCount) - 1)].map { Array(UnsafeBufferPointer(start: b.floatChannelData![$0], count: Int(b.frameLength))) }
    if let upTo { let n = min(x[0].count, Int(upTo * 48000)); for c in 0..<2 { x[c] = Array(x[c].prefix(n)); for i in 0..<480 where n > 480 { x[c][n - 1 - i] *= Float(i) / 480 } } }
    return x
}

// Everything louder by the same amount, so that the film is not quiet next to others. The few highest peaks are held under -1.5 dB: the volume goes down 5 ms before them and comes back after.
func louder(_ track: inout [[Float]], _ dB: Double) {
    let up = Float(pow(10, dB / 20)), top = Float(pow(10, -1.5 / 20)), n = track[0].count, near = 240, block = 48
    var need = [Float](repeating: 1, count: n / block + 1)
    for i in 0..<n { let p = max(abs(track[0][i]), abs(track[1][i])) * up; if p > top { need[i / block] = min(need[i / block], top / p) } }
    let k = near / block, held = need.indices.map { j in need[max(0, j - 2 * k)...min(need.count - 1, j + 2 * k)].min()! }
    let calm = held.indices.map { j in let s = held[max(0, j - k)...min(held.count - 1, j + k)]; return s.reduce(0, +) / Float(s.count) }
    for i in 0..<n { let j = i / block, f = Float(i % block) / Float(block), g = up * (calm[j] * (1 - f) + calm[min(calm.count - 1, j + 1)] * f); track[0][i] *= g; track[1][i] *= g }
    print(String(format: "  sound %.1f dB louder, peaks held down in %.1f%% of the time, by at most %.1f dB", dB, 100 * Double(calm.filter { $0 < 0.99 }.count) / Double(calm.count), -20 * log10(Double(calm.min()!))))
}

func join() async throws {
    let m = AVMutableComposition(), pic = m.addMutableTrack(withMediaType: .video, preferredTrackID: kCMPersistentTrackID_Invalid)!
    let sea = CGColor(srgbRed: 0x08 / 255, green: 0x22 / 255, blue: 0x2b / 255, alpha: 1), black = CGColor(gray: 0, alpha: 1)
    var at = CMTime.zero, steps: [AVMutableVideoCompositionInstruction] = [], kept: [AVURLAsset] = [], track: [[Float]] = [[], []]
    func put(_ video: String, _ from: String, begins: Double = 0, upTo: Double? = nil, fadeIn: Bool = false, fadeOut: Double = 0) async throws {
        let v = AVURLAsset(url: url(video)), t = try await v.loadTracks(withMediaType: .video)[0], r = try await t.load(.timeRange)      // should a picture begin after its sound, that gap stays
        let n = Int((r.end.seconds * Double(FPS) + 0.01).rounded(.down)), long = CMTime(value: CMTimeValue(n), timescale: CMTimeScale(FPS))      // whole pictures only
        try pic.insertTimeRange(CMTimeRange(start: .zero, duration: long), of: t, at: at); kept.append(v)
        let layer = AVMutableVideoCompositionLayerInstruction(assetTrack: pic), step = AVMutableVideoCompositionInstruction()
        step.timeRange = CMTimeRange(start: at, duration: long); step.layerInstructions = [layer]; step.backgroundColor = fadeIn ? sea : black
        if fadeIn { layer.setOpacityRamp(fromStartOpacity: 0, toEndOpacity: 1, timeRange: CMTimeRange(start: at, duration: CMTime(value: 12, timescale: CMTimeScale(FPS)))) }      // like every new slide: 0.4 s
        if fadeOut > 0 { let d = CMTime(seconds: fadeOut, preferredTimescale: CMTimeScale(FPS)); layer.setOpacityRamp(fromStartOpacity: 1, toEndOpacity: 0, timeRange: CMTimeRange(start: at + long - d, duration: d)) }
        steps.append(step)
        let s = try sound(from, upTo), start = Int(((at.seconds + begins) * 48000).rounded()), end = Int(((at + long).seconds * 48000).rounded())
        if start + s[0].count > end + 4800 { print(String(format: "  the sound of %@ is %.2f s longer than its picture", from, Double(start + s[0].count - end) / 48000)) }
        for c in 0..<2 { track[c] += [Float](repeating: 0, count: max(0, start - track[c].count)); track[c] += s[c]; track[c] = Array(track[c].prefix(end)); track[c] += [Float](repeating: 0, count: end - track[c].count) }
        print(String(format: "%2d:%04.1f  %@", Int(at.seconds) / 60, at.seconds.truncatingRemainder(dividingBy: 60), (video as NSString).lastPathComponent)); at = at + long
    }
    try await put("\(VIDEO)/room_1_opening.mp4", "\(VIDEO)/room_1_opening.mp4")
    try await put("\(VIDEO)/clips_blurred.mp4", "\(OUT)/clips_level.wav")                   // as loud as the voice: documentary_clips_level.py
    try await put("\(OUT)/title.mp4", voice("0a"), begins: Double(try String(contentsOfFile: "\(OUT)/title_voice_begins.txt", encoding: .utf8))!)
    for c in CHAPTERS {
        try await put("\(OUT)/chapter_\(c).mp4", voice(c), upTo: STOP[c], fadeOut: c == "credits" ? 1 : 0)
        if c == "11" { try await put("\(VIDEO)/room_2_end_of_chapter_11.mp4", "\(VIDEO)/room_2_end_of_chapter_11.mp4", fadeIn: true) }
        if c == "13" { try await put("\(VIDEO)/room_3_before_the_credits.mp4", "\(VIDEO)/room_3_before_the_credits.mp4", fadeIn: true) }
    }
    louder(&track, 4)
    do { let q = AVAudioFormat(standardFormatWithSampleRate: 48000, channels: 2)!, n = track[0].count, f = try AVAudioFile(forWriting: url("\(OUT)/sound.wav"), settings: [AVFormatIDKey: kAudioFormatLinearPCM, AVSampleRateKey: 48000, AVNumberOfChannelsKey: 2, AVLinearPCMBitDepthKey: 24], commonFormat: .pcmFormatFloat32, interleaved: false)
        let b = AVAudioPCMBuffer(pcmFormat: q, frameCapacity: AVAudioFrameCount(n))!; b.frameLength = b.frameCapacity
        for c in 0..<2 { track[c].withUnsafeBufferPointer { b.floatChannelData![c].update(from: $0.baseAddress!, count: n) } }; try f.write(from: b) }
    let s = AVURLAsset(url: url("\(OUT)/sound.wav")), a = try await s.loadTracks(withMediaType: .audio)[0]
    try m.addMutableTrack(withMediaType: .audio, preferredTrackID: kCMPersistentTrackID_Invalid)!.insertTimeRange(CMTimeRange(start: .zero, duration: at), of: a, at: .zero)
    let c = AVMutableVideoComposition(); c.instructions = steps; c.renderSize = CGSize(width: W, height: H); c.frameDuration = CMTime(value: 1, timescale: CMTimeScale(FPS))
    c.colorPrimaries = AVVideoColorPrimaries_ITU_R_709_2; c.colorTransferFunction = AVVideoTransferFunction_ITU_R_709_2; c.colorYCbCrMatrix = AVVideoYCbCrMatrix_ITU_R_709_2
    let file = "\(VIDEO)/something-fishy.mp4", part = "\(OUT)/joined.mp4"; try? FileManager.default.removeItem(atPath: part)
    let e = AVAssetExportSession(asset: m, presetName: AVAssetExportPreset1920x1080)!; e.videoComposition = c; e.shouldOptimizeForNetworkUse = true
    try await e.export(to: url(part), as: .mp4)
    try? FileManager.default.removeItem(atPath: file); try FileManager.default.moveItem(atPath: part, toPath: file)      // only this script's own film
    print(String(format: "%d:%04.1f  the end; %.0f MB, %@", Int(at.seconds) / 60, at.seconds.truncatingRemainder(dividingBy: 60), Double((try FileManager.default.attributesOfItem(atPath: file)[.size] as! Int)) / 1e6, file)); _ = kept
}

setvbuf(stdout, nil, _IOLBF, 0)
try FileManager.default.createDirectory(atPath: OUT, withIntermediateDirectories: true)
let app = NSApplication.shared; app.setActivationPolicy(.accessory)
Task { @MainActor in
    do {
        switch args.dropFirst().first { case "title": try await title(); case "chapter": try await chapter(args[2]); case "join": try await join(); default: fail("title, chapter NAME or join") }
        exit(0)
    } catch { fail("\(error)") }
}
app.run()
