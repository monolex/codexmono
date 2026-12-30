import CoreGraphics
import CoreText
import Foundation

let cellWidth = 17, cellHeight = 37
let columns = 3, rows = 2
let em = 28.0

func capture(_ font: CTFont, _ glyph: CGGlyph, clip: Bool) -> String {
    let width = columns * cellWidth, height = rows * cellHeight
    let context = CGContext(data: nil, width: width, height: height, bitsPerComponent: 8,
                            bytesPerRow: width, space: CGColorSpaceCreateDeviceGray(),
                            bitmapInfo: CGImageAlphaInfo.alphaOnly.rawValue)!
    context.setAllowsFontSmoothing(false)
    context.setShouldSmoothFonts(false)
    context.setAllowsAntialiasing(true)
    context.setShouldAntialias(true)
    context.setAllowsFontSubpixelPositioning(true)
    context.setShouldSubpixelPositionFonts(true)
    context.setAllowsFontSubpixelQuantization(false)
    context.setShouldSubpixelQuantizeFonts(false)
    context.setFillColor(gray: 1, alpha: 1)
    for row in 0..<rows {
        context.saveGState()
        if clip {
            context.clip(to: CGRect(x: 0, y: row * cellHeight, width: width, height: cellHeight))
        }
        let baseline = (Double(row) + 0.5) * Double(cellHeight) - em * 0.36
        let origins = (0..<columns).map { column in
            CGPoint(x: (Double(column) + 0.5) * Double(cellWidth) - em * 0.30, y: baseline)
        }
        CTFontDrawGlyphs(font, Array(repeating: glyph, count: columns), origins, columns, context)
        context.restoreGState()
    }
    return Data(bytes: context.data!, count: width * height).base64EncodedString()
}

struct Sheet: Encodable {
    let width: Int
    let height: Int
    let masks: [String: [String: String]]
}

var captures = [String: [String: String]]()
for (name, path) in zip(["codex", "jetbrains", "plex", "source"], CommandLine.arguments.dropFirst()) {
    let url = URL(fileURLWithPath: path)
    let base = (CTFontManagerCreateFontDescriptorsFromURL(url as CFURL) as! [CTFontDescriptor])[0]
    let descriptor = CTFontDescriptorCreateCopyWithVariation(base, 0x77676874 as CFNumber, 400)
    let font = CTFontCreateWithFontDescriptor(descriptor, em, nil)
    var code: UniChar = 0x2591
    var glyph = CGGlyph()
    CTFontGetGlyphsForCharacters(font, &code, &glyph, 1)
    captures[name] = ["natural": capture(font, glyph, clip: false),
                      "clipped": capture(font, glyph, clip: true)]
}
let encoder = JSONEncoder()
encoder.outputFormatting = [.sortedKeys, .withoutEscapingSlashes]
let sheet = Sheet(width: columns * cellWidth, height: rows * cellHeight, masks: captures)
FileHandle.standardOutput.write(try encoder.encode(sheet))
