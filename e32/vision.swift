// Read one image from standard input. Return lines in normalized top-left coordinates.
import Foundation
import Vision

struct Line: Encodable {
    let text: String
    let confidence: Float
    let x, y, width, height: Double
}

let input = FileHandle.standardInput.readDataToEndOfFile()
let request = VNRecognizeTextRequest()
request.recognitionLevel = .accurate
request.usesLanguageCorrection = false
try VNImageRequestHandler(data: input, options: [:]).perform([request])
let lines = (request.results ?? []).compactMap { item -> Line? in
    guard let candidate = item.topCandidates(1).first else { return nil }
    let b = item.boundingBox
    return Line(text: candidate.string, confidence: candidate.confidence,
                x: b.midX, y: 1 - b.midY, width: b.width, height: b.height)
}
FileHandle.standardOutput.write(try JSONEncoder().encode(lines))
