// Records the Mac's main screen with its own sound (no microphone, no mouse pointer) into one file. For the owner's preview of the clips; nothing leaves this Mac.
//
//   swiftc -O scripts/analysis/documentary_record.swift -o data/film/record
//   data/film/record check                                     # may it record the screen? Records nothing
//   data/film/record documentary/video/clips.mov 100           # the owner starts it: 100 seconds; Ctrl-C stops earlier and keeps the file
//
// An existing file is never replaced. macOS asks once for the permission "Screen & System Audio Recording".
import AVFoundation
import ScreenCaptureKit

final class Watch: NSObject, SCStreamDelegate, SCRecordingOutputDelegate {
    var finished = false
    func stream(_ stream: SCStream, didStopWithError error: Error) { print("stopped:", error.localizedDescription); exit(1) }
    func recordingOutput(_ output: SCRecordingOutput, didFailWithError error: Error) { print("failed:", error.localizedDescription); exit(1) }
    func recordingOutputDidStartRecording(_ output: SCRecordingOutput) { print("RECORDING. Now go to the film, F for full screen, then space.") }
    func recordingOutputDidFinishRecording(_ output: SCRecordingOutput) { finished = true }
}

setbuf(stdout, nil)
let args = CommandLine.arguments
if args.count == 2, args[1] == "check" {
    print(CGPreflightScreenCaptureAccess() ? "allowed: this app may record the screen" : "not allowed yet: macOS will ask when a recording starts")
    exit(0)
}
guard args.count == 3, let seconds = Double(args[2]), seconds > 0, seconds <= 300 else { print("usage: record OUT.mov SECONDS (at most 300)"); exit(1) }
let out = URL(fileURLWithPath: args[1])
guard !FileManager.default.fileExists(atPath: out.path) else { print("\(args[1]) is there already, choose another name"); exit(1) }
guard CGPreflightScreenCaptureAccess() || CGRequestScreenCaptureAccess() else {
    print("Not allowed. System Settings > Privacy & Security > Screen & System Audio Recording: switch on the app this runs in, then start again.")
    exit(1)
}

let watch = Watch()
var stop = false
signal(SIGINT, SIG_IGN)
let interrupt = DispatchSource.makeSignalSource(signal: SIGINT, queue: .main)
interrupt.setEventHandler { stop = true }
interrupt.resume()

Task { @MainActor in
    do {
        let content = try await SCShareableContent.excludingDesktopWindows(false, onScreenWindowsOnly: true)
        guard let display = content.displays.first(where: { $0.displayID == CGMainDisplayID() }) ?? content.displays.first else { print("no screen found"); exit(1) }
        let filter = SCContentFilter(display: display, excludingWindows: [])
        let c = SCStreamConfiguration()
        c.width = Int(filter.contentRect.width * CGFloat(filter.pointPixelScale))
        c.height = Int(filter.contentRect.height * CGFloat(filter.pointPixelScale))
        c.minimumFrameInterval = CMTime(value: 1, timescale: 60)
        c.showsCursor = false
        c.capturesAudio = true
        c.sampleRate = 48000
        c.channelCount = 2
        let r = SCRecordingOutputConfiguration()
        r.outputURL = out
        r.outputFileType = .mov
        r.videoCodecType = .hevc
        let stream = SCStream(filter: filter, configuration: c, delegate: watch)
        try stream.addRecordingOutput(SCRecordingOutput(configuration: r, delegate: watch))
        try await stream.startCapture()
        let end = Date().addingTimeInterval(seconds)
        while Date() < end, !stop { try await Task.sleep(nanoseconds: 100_000_000) }
        try await stream.stopCapture()
        for _ in 0..<50 where !watch.finished { try await Task.sleep(nanoseconds: 100_000_000) }
        let d = try await AVURLAsset(url: out).load(.duration).seconds
        print(String(format: "done: %@, %d x %d, %.1f s", args[1], c.width, c.height, d))
        exit(0)
    } catch { print("failed:", error.localizedDescription); exit(1) }
}
RunLoop.main.run()
