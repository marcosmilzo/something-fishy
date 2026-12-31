// Which of macOS's two ways to cut a person out of a picture is cleaner on our camera? Both on the same stills, over the film's dark water. Nothing leaves this Mac.
//   swiftc -O scripts/analysis/documentary_cutout_test.swift -o data/film/cutout_test && data/film/cutout_test data/film/camera/still_1.jpg data/film/camera/still_7.jpg
import AppKit
import CoreImage
import Vision
let ctx = CIContext()
func save(_ i: CIImage, _ path: String) { try! ctx.writeJPEGRepresentation(of: i, to: URL(fileURLWithPath: path), colorSpace: CGColorSpace(name: CGColorSpace.sRGB)!) }
for path in CommandLine.arguments.dropFirst() {
  let img = CIImage(contentsOf: URL(fileURLWithPath: path))!, base = String(path.dropLast(4)), back = CIImage(color: CIColor(red: 0.03, green: 0.13, blue: 0.17)).cropped(to: img.extent)
  func over(_ m: CVPixelBuffer) -> CIImage {
    let k = CIImage(cvPixelBuffer: m), s = k.transformed(by: CGAffineTransform(scaleX: img.extent.width / k.extent.width, y: img.extent.height / k.extent.height))
    print(path, "mask", k.extent.size); return img.applyingFilter("CIBlendWithMask", parameters: ["inputBackgroundImage": back, "inputMaskImage": s])
  }
  let h = VNImageRequestHandler(ciImage: img)
  let a = VNGeneratePersonSegmentationRequest(); a.qualityLevel = .accurate; a.outputPixelFormat = kCVPixelFormatType_OneComponent8
  let b = VNGenerateForegroundInstanceMaskRequest(), c = VNGeneratePersonInstanceMaskRequest()
  try h.perform([a, b, c])
  save(over(a.results![0].pixelBuffer), base + "_person.jpg")
  if let r = b.results?.first { print("subjects", r.allInstances.count); save(over(try r.generateScaledMaskForImage(forInstances: r.allInstances, from: h)), base + "_subject.jpg") }
  if let r = c.results?.first { print("people", r.allInstances.count); save(over(try r.generateScaledMaskForImage(forInstances: r.allInstances, from: h)), base + "_people.jpg") }
}
