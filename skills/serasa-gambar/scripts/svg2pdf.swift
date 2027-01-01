// svg2pdf keluar.pdf a.svg b.svg …  : tiap SVG lembar A3 jadi satu halaman PDF vektor. Capnya diambil dari env CAP
import Cocoa
import WebKit
import PDFKit
let a = CommandLine.arguments, W: CGFloat = 1190.55, H: CGFloat = 841.89
class T: NSObject, WKNavigationDelegate {
  let doc = PDFDocument(); var i = 2; var web: WKWebView!
  func mulai() { let c = WKWebViewConfiguration(); web = WKWebView(frame: NSRect(x: 0, y: 0, width: W, height: H), configuration: c); web.navigationDelegate = self; lanjut() }
  func lanjut() {
    if i >= a.count { doc.write(to: URL(fileURLWithPath: a[1])); print("\(doc.pageCount) halaman"); exit(0) }
    guard var s = try? String(contentsOfFile: a[i], encoding: .utf8), let r = s.range(of: ">") else { print("gagal baca \(a[i])"); exit(1) }
    var k = String(s[..<r.upperBound]); s = String(s[r.upperBound...])
    k = k.replacingOccurrences(of: "width=\"[0-9.]+\" height=\"[0-9.]+\" viewBox=\"[^\"]+\"", with: "width=\"\(W)\" height=\"\(H)\" viewBox=\"0 0 420 297\"", options: .regularExpression)
    let cap = ProcessInfo.processInfo.environment["CAP"] ?? ""
    let ex = cap.isEmpty ? "" : "<rect x=\"374\" y=\"93\" width=\"35.5\" height=\"20\" fill=\"#fff\" stroke=\"#d0021b\" stroke-width=\".5\"/><text x=\"391.75\" y=\"102\" text-anchor=\"middle\" font-size=\"5\" font-weight=\"700\" fill=\"#d0021b\">\(cap)</text><text x=\"391.75\" y=\"108.5\" text-anchor=\"middle\" font-size=\"2.8\" fill=\"#d0021b\">BELUM BUAT DIBANGUN</text>"
    s = s.replacingOccurrences(of: "</svg>", with: ex + "</svg>")
    web.loadHTMLString("<html><head><style>*{margin:0;padding:0}body{width:\(W)px;height:\(H)px;overflow:hidden}svg{display:block}</style></head><body>\(k)\(s)</body></html>", baseURL: nil)
  }
  func webView(_ w: WKWebView, didFinish n: WKNavigation!) {
    let c = WKPDFConfiguration(); c.rect = CGRect(x: 0, y: 0, width: W, height: H)
    w.createPDF(configuration: c) { r in
      switch r { case .success(let d): if let p = PDFDocument(data: d)?.page(at: 0) { self.doc.insert(p, at: self.doc.pageCount) } ; case .failure(let e): print("gagal \(a[self.i]) \(e)") }
      self.i += 1; self.lanjut() }
  }
}
let app = NSApplication.shared; app.setActivationPolicy(.prohibited); let t = T(); t.mulai(); app.run()
