import Foundation
import PDFKit
guard CommandLine.arguments.count == 2, let doc = PDFDocument(url: URL(fileURLWithPath: CommandLine.arguments[1])) else { exit(1) }
for i in 0..<doc.pageCount {
    if let body = doc.page(at:i)?.string, !body.isEmpty {
        let data = try JSONSerialization.data(withJSONObject: ["page":i+1,"text":body])
        print(String(decoding:data,as:UTF8.self))
    }
}
