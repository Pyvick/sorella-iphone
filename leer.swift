// Lee una captura del iPhone. Devuelve cada texto con su lugar, cuánto color mora tiene alrededor, que es como se ve una respuesta elegida, y cuánto negro hay.
import Foundation
import Vision
import CoreGraphics
import ImageIO

func principal() -> Int32 {
    guard CommandLine.arguments.count > 1 else { return 1 }
    let url = URL(fileURLWithPath: CommandLine.arguments[1])
    guard let src = CGImageSourceCreateWithURL(url as CFURL, nil), let img = CGImageSourceCreateImageAtIndex(src, 0, nil) else {
        print("{\"error\":\"no se abre la captura\"}")
        return 1
    }
    let W = img.width, H = img.height
    var px = [UInt8](repeating: 0, count: W * H * 4)
    px.withUnsafeMutableBytes { p in
        if let c = CGContext(data: p.baseAddress, width: W, height: H, bitsPerComponent: 8, bytesPerRow: W * 4,
                             space: CGColorSpace(name: CGColorSpace.sRGB) ?? CGColorSpaceCreateDeviceRGB(), bitmapInfo: CGImageAlphaInfo.premultipliedLast.rawValue) {
            c.draw(img, in: CGRect(x: 0, y: 0, width: W, height: H))
        }
    }
    let datos = px
    func cuenta(_ x0: Int, _ y0: Int, _ x1: Int, _ y1: Int, _ r: Int, _ g: Int, _ b: Int, _ margen: Int) -> Int {
        let a = max(0, y0), z = min(H, y1), c = max(0, x0), d = min(W, x1)
        if a >= z || c >= d { return 0 }
        var n = 0
        for y in a..<z {
            for x in c..<d {
                let i = (y * W + x) * 4
                let dr = abs(Int(datos[i]) - r)
                let dg = abs(Int(datos[i + 1]) - g)
                let db = abs(Int(datos[i + 2]) - b)
                if dr < margen && dg < margen && db < margen { n += 1 }
            }
        }
        return n
    }
    let pide = VNRecognizeTextRequest()
    pide.recognitionLevel = .accurate
    pide.usesLanguageCorrection = false
    pide.recognitionLanguages = ["en-US"]
    pide.minimumTextHeight = 0.008
    var falla = ""
    do {
        try VNImageRequestHandler(cgImage: img, options: [:]).perform([pide])
    } catch let e {
        falla = "\(e)"
    }
    var textos: [[String: Any]] = []
    for o in pide.results ?? [] {
        guard let t = o.topCandidates(1).first else { continue }
        let b = o.boundingBox
        let x: Double = Double(b.midX) * Double(W)
        let y: Double = (1.0 - Double(b.midY)) * Double(H)
        let w: Double = Double(b.width) * Double(W)
        let h: Double = Double(b.height) * Double(H)
        let ix0: Int = Int(x - w / 2) - 48
        let iy0: Int = Int(y - h / 2) - 40
        let ix1: Int = Int(x + w / 2) + 48
        let iy1: Int = Int(y + h / 2) + 40
        let m: Int = cuenta(ix0, iy0, ix1, iy1, 123, 31, 71, 30)
        textos.append(["t": t.string, "x": x, "y": y, "w": w, "h": h, "m": m])
    }
    let y0 = Int(Double(H) * 0.09), y1 = Int(Double(H) * 0.86)
    let oscuros: Int = cuenta(0, y0, W, y1, 0, 0, 0, 6)
    let negro: Double = Double(oscuros) / Double(W * (y1 - y0))
    let sale: [String: Any] = ["w": W, "h": H, "negro": negro, "error": falla, "textos": textos]
    guard let d = try? JSONSerialization.data(withJSONObject: sale), let s = String(data: d, encoding: .utf8) else { return 1 }
    print(s)
    return 0
}
exit(principal())
