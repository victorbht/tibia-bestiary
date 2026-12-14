import Foundation
import Vision
import ImageIO
import CoreImage

struct Box: Codable { let x: Double; let y: Double; let width: Double; let height: Double }
struct Line: Codable { let text: String; let confidence: Float; let box: Box }
struct Capture: Codable { let width: Int; let height: Int; let lines: [Line] }
func box(_ r: CGRect) -> Box { Box(x: r.minX, y: 1-r.maxY, width: r.width, height: r.height) }
func recognize(_ path: String) throws -> Capture {
    let url=URL(fileURLWithPath:path)
    guard let source=CGImageSourceCreateWithURL(url as CFURL,nil),let cg=CGImageSourceCreateImageAtIndex(source,0,nil) else { throw NSError(domain:"MarketCapture",code:1,userInfo:[NSLocalizedDescriptionKey:"Não foi possível abrir a imagem."]) }
    func read(_ image: CGImage, region: CGRect? = nil) throws -> [Line] {
        let request=VNRecognizeTextRequest()
        request.recognitionLevel = .accurate
        request.usesLanguageCorrection = false
        request.recognitionLanguages = ["en-US"]
        request.minimumTextHeight = 0.003
        try VNImageRequestHandler(cgImage:image,options:[:]).perform([request])
        return (request.results ?? []).compactMap { observation -> Line? in
            guard let candidate=observation.topCandidates(1).first else{return nil}
            var mapped=box(observation.boundingBox)
            if let r=region { mapped=Box(x:r.minX+mapped.x*r.width,y:r.minY+mapped.y*r.height,width:mapped.width*r.width,height:mapped.height*r.height) }
            return Line(text:candidate.string,confidence:candidate.confidence,box:mapped)
        }
    }
    var lines=try read(cg)
    let headers:Set<String>=["selloffers","buyoffers","createoffer"]
    func normalized(_ value:String)->String { value.lowercased().filter{$0.isLetter} }
    func addHeader(_ candidate:Line) {
        let key=normalized(candidate.text)
        if let index=lines.firstIndex(where:{normalized($0.text)==key && abs($0.box.x-candidate.box.x)<0.01 && abs($0.box.y-candidate.box.y)<0.008}) {
            if candidate.confidence>lines[index].confidence { lines[index]=candidate }
        } else { lines.append(candidate) }
    }
    func completeHeaders()->Bool { headers.allSatisfy{key in lines.contains{normalized($0.text)==key && $0.confidence>=0.8}} }
    if !completeHeaders() {
        // Retry only missing headings at higher contrast/scale. Never replace numeric price cells.
        let base=CIImage(cgImage:cg)
        let context=CIContext()
        let scale=min(2.0,sqrt(16000000.0/(Double(cg.width)*Double(cg.height))))
        for candidate in [base.applyingFilter("CIColorControls",parameters:[kCIInputContrastKey:2.0,kCIInputSaturationKey:0]),
                          base.applyingFilter("CIColorInvert").applyingFilter("CIColorControls",parameters:[kCIInputContrastKey:1.6,kCIInputSaturationKey:0])] {
            let scaled=candidate.applyingFilter("CILanczosScaleTransform",parameters:[kCIInputScaleKey:max(1,scale),kCIInputAspectRatioKey:1.0])
            if let enhanced=context.createCGImage(scaled,from:scaled.extent) {
                for line in try read(enhanced) where headers.contains(normalized(line.text)) { addHeader(line) }
            }
            if completeHeaders(){break}
        }
    }
    // Re-read the low-contrast item list at 4x; never substitute the search field.
    func label(_ value:String)->Line? { lines.first { $0.text.lowercased().filter { $0.isLetter } == value } }
    if let sell=label("selloffers"),let buy=label("buyoffers"),let end=label("createoffer"),end.box.y>buy.box.y {
        let region=CGRect(x:max(0,sell.box.x-0.11),y:buy.box.y,width:min(0.11,sell.box.x),height:end.box.y-buy.box.y)
        let pixels=CGRect(x:region.minX*Double(cg.width),y:region.minY*Double(cg.height),width:region.width*Double(cg.width),height:region.height*Double(cg.height)).integral
        if let crop=cg.cropping(to:pixels) {
            let actual=CGRect(x:pixels.minX/Double(cg.width),y:pixels.minY/Double(cg.height),width:pixels.width/Double(cg.width),height:pixels.height/Double(cg.height))
            let base=CIImage(cgImage:crop)
            let context=CIContext()
            for image in [base,base.applyingFilter("CIColorControls",parameters:[kCIInputContrastKey:2.5,kCIInputBrightnessKey:0.1,kCIInputSaturationKey:0])] {
                let scaled=image.applyingFilter("CILanczosScaleTransform",parameters:[kCIInputScaleKey:4.0,kCIInputAspectRatioKey:1.0])
                if let enhanced=context.createCGImage(scaled,from:scaled.extent) { lines += try read(enhanced,region:actual) }
            }
        }
    }
    return Capture(width:cg.width,height:cg.height,lines:lines)
}
guard CommandLine.arguments.count == 2 else { fputs("Uso: recognize <captura.png>\n",stderr);exit(2) }
do {
    let data=try JSONEncoder().encode(recognize(CommandLine.arguments[1]))
    FileHandle.standardOutput.write(data)
} catch { fputs("Falha na leitura: \(error.localizedDescription)\n",stderr);exit(1) }
