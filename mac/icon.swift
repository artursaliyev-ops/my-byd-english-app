// Draws the Android launcher icon (white headphones, blue sound bars) as a Mac icon: icon.swift <out.png>
import AppKit

let size = 1024.0
let image = NSBitmapImageRep(bitmapDataPlanes: nil, pixelsWide: Int(size), pixelsHigh: Int(size), bitsPerSample: 8, samplesPerPixel: 4,
                             hasAlpha: true, isPlanar: false, colorSpaceName: .deviceRGB, bytesPerRow: 0, bitsPerPixel: 0)!
NSGraphicsContext.current = NSGraphicsContext(bitmapImageRep: image)
let g = NSGraphicsContext.current!.cgContext

g.addPath(CGPath(roundedRect: CGRect(x: 100, y: 100, width: 824, height: 824), cornerWidth: 185, cornerHeight: 185, transform: nil))
g.setFillColor(CGColor(red: 0x20 / 255, green: 0x23 / 255, blue: 0x2A / 255, alpha: 1))
g.fillPath()

// The drawing's own 108-unit box, y down, centred on its middle (54, 58).
g.translateBy(x: size / 2, y: size / 2)
g.scaleBy(x: 9.4, y: -9.4)
g.translateBy(x: -54, y: -58)
let white = CGColor(gray: 1, alpha: 1)
g.setLineCap(.round)
g.setStrokeColor(white)
g.setLineWidth(7)
g.move(to: CGPoint(x: 33, y: 64))
g.addLine(to: CGPoint(x: 33, y: 55))
g.addArc(center: CGPoint(x: 54, y: 55), radius: 21, startAngle: .pi, endAngle: 0, clockwise: false)
g.addLine(to: CGPoint(x: 75, y: 64))
g.strokePath()
g.setFillColor(white)
for x in [26.0, 67.0] {
    g.addPath(CGPath(roundedRect: CGRect(x: x, y: 58, width: 15, height: 24), cornerWidth: 7, cornerHeight: 7, transform: nil))
}
g.fillPath()
g.setStrokeColor(CGColor(red: 0x33 / 255, green: 0x88 / 255, blue: 1, alpha: 1))
g.setLineWidth(4.5)
for (x, top, bottom) in [(47.0, 66.0, 74.0), (54.0, 61.0, 79.0), (61.0, 66.0, 74.0)] {
    g.move(to: CGPoint(x: x, y: top))
    g.addLine(to: CGPoint(x: x, y: bottom))
}
g.strokePath()
try! image.representation(using: .png, properties: [:])!.write(to: URL(fileURLWithPath: CommandLine.arguments[1]))
