// The logo of something-fishy: the name with the film's fish (a chess pawn lying down) as the hyphen, and the fish alone as an icon.
//
//   swift scripts/analysis/something_fishy_logo.swift          # writes docs/logo/*.svg and *.png
//
// The letters (Georgia Bold, from macOS) become plain shapes, so the logo looks the same on every computer. Same fish and colours as documentary_frames.scenes.js.
import AppKit
import CoreText

let folder = URL(fileURLWithPath: "docs/logo"), INK = "#08222b", WHITE = "#eef7f4"
let fish = """
<path fill="#c9502f" d="M13-8Q2-34-20-30Q-13-12-17-8ZM9 8Q2 25-13 26Q-7 12-8 8Z"/>\
<g fill="#ff7a59"><circle cx="34" cy="0" r="16.5"/><ellipse cx="17" cy="0" rx="4.5" ry="17"/><path d="M17-10Q-12-7-36-20L-36 20Q-12 7 17 10Z"/><path d="M-37-24Q-44 0-37 24L-47 27Q-54 0-47-27Z"/></g>\
<ellipse cx="40" cy="-4.5" rx="3.2" ry="1.9" transform="rotate(-20 40 -4.5)" fill="\(INK)"/>
"""
let font = CTFontCreateWithName("Georgia-Bold" as CFString, 100, nil)
precondition((CTFontCopyPostScriptName(font) as String) == "Georgia-Bold")

func outline(_ word: String, _ x0: CGFloat) -> (String, CGFloat) {                        // the word as shapes, and its width; the baseline is y = 0
  let text = NSMutableAttributedString(string: word, attributes: [.font: font, .ligature: 0])
  if word.hasPrefix("fi") { text.addAttribute(.kern, value: 7, range: NSRange(location: 0, length: 1)) }     // the f's hook ran into the dot of the i
  let line = CTLineCreateWithAttributedString(text)
  var d = ""; let f = { (p: CGPoint) in String(format: "%.1f %.1f", p.x, -p.y) }
  for run in CTLineGetGlyphRuns(line) as! [CTRun] {
    let n = CTRunGetGlyphCount(run); var g = [CGGlyph](repeating: 0, count: n), at = [CGPoint](repeating: .zero, count: n)
    CTRunGetGlyphs(run, CFRange(), &g); CTRunGetPositions(run, CFRange(), &at)
    for i in 0..<n {
      var move = CGAffineTransform(translationX: x0 + at[i].x, y: 0)
      CTFontCreatePathForGlyph(font, g[i], &move)?.applyWithBlock { e in let p = e.pointee.points
        switch e.pointee.type {
        case .moveToPoint: d += "M" + f(p[0]); case .addLineToPoint: d += "L" + f(p[0]); case .addQuadCurveToPoint: d += "Q" + f(p[0]) + " " + f(p[1])
        case .addCurveToPoint: d += "C" + f(p[0]) + " " + f(p[1]) + " " + f(p[2]); case .closeSubpath: d += "Z"; @unknown default: break }
      }
    }
  }
  return (d, CTLineGetTypographicBounds(line, nil, nil, nil))
}
let K: CGFloat = 1.1, GAP: CGFloat = 12, (left, w1) = outline("something", 0), fx = w1 + GAP + 53 * K, (right, w2) = outline("fishy", fx + 50.5 * K + GAP), W = fx + 50.5 * K + GAP + w2
func word(_ color: String) -> String { "<path fill=\"\(color)\" d=\"\(left)\(right)\"/><g transform=\"translate(\(String(format: "%.1f", fx)) -25) scale(\(K))\">\(fish)</g>" }
let box = String(format: "viewBox=\"-6 -88 %.0f 120\" width=\"%.0f\" height=\"120\"", W + 12, W + 12), ns = "xmlns=\"http://www.w3.org/2000/svg\" role=\"img\""
let k = 1040 / W
let files = [
  "logo-dark.svg": "<svg \(ns) aria-label=\"something-fishy\" \(box)>\(word(WHITE))</svg>",       // light letters, for dark pages and the film
  "logo-light.svg": "<svg \(ns) aria-label=\"something-fishy\" \(box)>\(word(INK))</svg>",
  "icon.svg": "<svg \(ns) aria-label=\"something-fishy\" viewBox=\"0 0 120 120\" width=\"120\" height=\"120\"><rect width=\"120\" height=\"120\" rx=\"26\" fill=\"#0f3d4b\"/><g transform=\"translate(61.5 61) scale(0.88)\">\(fish)</g></svg>",
  "social.svg": "<svg \(ns) viewBox=\"0 0 1280 640\" width=\"1280\" height=\"640\"><rect width=\"1280\" height=\"640\" fill=\"\(INK)\"/><g transform=\"translate(120 345) scale(\(String(format: "%.4f", k)))\">\(word(WHITE))</g></svg>",
]
for (name, text) in files { try! text.write(to: folder.appendingPathComponent(name), atomically: true, encoding: .utf8) }
for (name, w, h) in [("icon", 512, 512), ("social", 1280, 640)] {                         // GitHub takes the shared picture only as PNG or JPG
  let rep = NSBitmapImageRep(bitmapDataPlanes: nil, pixelsWide: w, pixelsHigh: h, bitsPerSample: 8, samplesPerPixel: 4, hasAlpha: true, isPlanar: false, colorSpaceName: .deviceRGB, bytesPerRow: 0, bitsPerPixel: 0)!
  NSGraphicsContext.current = NSGraphicsContext(bitmapImageRep: rep)
  NSImage(contentsOf: folder.appendingPathComponent(name + ".svg"))!.draw(in: NSRect(x: 0, y: 0, width: w, height: h))
  try! rep.representation(using: .png, properties: [:])!.write(to: folder.appendingPathComponent(name + ".png"))
}
print("width", W)
