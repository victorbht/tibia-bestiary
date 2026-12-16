import Foundation
import Vision
import ImageIO
import CoreImage

struct Box: Codable { let x: Double; let y: Double; let width: Double; let height: Double }
struct Line: Codable { let text: String; let confidence: Float; let box: Box }
struct Capture: Codable { let width: Int; let height: Int; let lines: [Line]; let empty_sides: [String] }
func box(_ r: CGRect) -> Box { Box(x: r.minX, y: 1-r.maxY, width: r.width, height: r.height) }
func recognize(_ path: String) throws -> Capture {
    let url=URL(fileURLWithPath:path)
    guard let source=CGImageSourceCreateWithURL(url as CFURL,nil),let cg=CGImageSourceCreateImageAtIndex(source,0,nil) else { throw NSError(domain:"MarketCapture",code:1,userInfo:[NSLocalizedDescriptionKey:"Não foi possível abrir a imagem."]) }
    let catalogURL=URL(fileURLWithPath:#filePath).deletingLastPathComponent().appendingPathComponent("ocr_catalog.json")
    let words=(try? JSONDecoder().decode([String].self,from:Data(contentsOf:catalogURL))) ?? []
    func read(_ image: CGImage, region: CGRect? = nil, names: Bool = false) throws -> [Line] {
        let request=VNRecognizeTextRequest()
        request.recognitionLevel = .accurate
        request.usesLanguageCorrection = names
        if names { request.customWords=words }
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
        let items=label("items")
        var nameLeft=items.map{max(0,$0.box.x+$0.box.width*0.8)} ?? max(0,sell.box.x-0.11)
        if let first=lines.filter({ row in row.confidence>=0.8 && row.box.x>=nameLeft && row.box.x<sell.box.x && row.box.y>buy.box.y+buy.box.height*2 && row.box.y<end.box.y && normalized(row.text) != "items" }).min(by:{$0.box.y<$1.box.y}) {
            nameLeft=max(nameLeft,first.box.x-0.001)
        }
        let region=CGRect(x:nameLeft,y:buy.box.y,width:max(0.001,sell.box.x-nameLeft),height:end.box.y-buy.box.y)
        let pixels=CGRect(x:region.minX*Double(cg.width),y:region.minY*Double(cg.height),width:region.width*Double(cg.width),height:region.height*Double(cg.height)).integral
        if let crop=cg.cropping(to:pixels) {
            let actual=CGRect(x:pixels.minX/Double(cg.width),y:pixels.minY/Double(cg.height),width:pixels.width/Double(cg.width),height:pixels.height/Double(cg.height))
            let base=CIImage(cgImage:crop)
            let context=CIContext()
            for image in [base,base.applyingFilter("CIColorControls",parameters:[kCIInputContrastKey:2.5,kCIInputBrightnessKey:0.1,kCIInputSaturationKey:0]),base.applyingFilter("CIColorInvert")] {
                let scaled=image.applyingFilter("CILanczosScaleTransform",parameters:[kCIInputScaleKey:4.0,kCIInputAspectRatioKey:1.0])
                if let enhanced=context.createCGImage(scaled,from:scaled.extent) { lines += try read(enhanced,region:actual,names:true) }
            }
        }
    }
    // Recover only an unreadable physical first price cell. Two enlarged passes
    // must agree, and a conflicting confident original number still blocks it.
    func number(_ text:String)->Int64? {
        let trimmed=text.trimmingCharacters(in:.whitespacesAndNewlines)
        guard trimmed.range(of:#"^(?:[0-9]+|[0-9]{1,3}(?:,[0-9]{3})+|[0-9]{1,3}(?:\.[0-9]{3})+)$"#,options:.regularExpression) != nil,
              let value=Int64(trimmed.replacingOccurrences(of:",",with:"").replacingOccurrences(of:".",with:"")),value>0,value<=1000000000000 else{return nil}
        return value
    }
    let offersEnd=label("createoffer")?.box.y ?? 1
    let priceHeaders=lines.filter{normalized($0.text)=="pieceprice" && $0.confidence>=0.8 && $0.box.y<offersEnd}
    let context=CIContext()
    for heading in priceHeaders {
        let h=heading.box,left=max(0,h.x-h.width*0.5),right=min(1,h.x+h.width*1.25)
        let tableLabels:Set<String>=["name","amount","totalprice","endsat","totalpriceendsat"]
        let aligned=lines.filter { row in
            tableLabels.contains(normalized(row.text)) && row.confidence>=0.8 &&
            row.box.height>=h.height*0.5 && row.box.height<=h.height*1.6 &&
            abs(row.box.y+row.box.height/2-(h.y+h.height/2))<=h.height*0.6
        }
        let rowScale=aligned.reduce(h.height){max($0,$1.box.height)}
        let shortHeight=aligned.reduce(h.height){min($0,$1.box.height)}
        let top=h.y+h.height
        var bottom=min(1,h.y+rowScale*2.2)
        if let name=aligned.first(where:{normalized($0.text)=="name"}) {
            let anchors=lines.filter { row in
                let b=row.box,x=b.x+b.width/2,y=b.y+b.height/2
                return row.confidence>=0.8 && b.x>=name.box.x && b.x<h.x+h.width*5 &&
                    !(left<=x && x<=right) && top<=y && y<=h.y+shortHeight*2.5
            }.map{$0.box.y+$0.box.height/2}
            if let first=anchors.min() {bottom=first+shortHeight*0.35}
        }
        func inside(_ row:Line)->Bool {
            let b=row.box,x=b.x+b.width/2,y=b.y+b.height/2
            return left<=x && x<=right && top<=y && y<=bottom
        }
        let original=lines.filter{inside($0)}
        let originalValues=Set(original.compactMap{row in row.confidence>=0.8 ? number(row.text):nil})
        if !original.isEmpty && original.allSatisfy({$0.confidence>=0.8 && number($0.text) != nil}) && originalValues.count==1 {continue}
        if originalValues.count>1 {continue}
        // Include the complete glyph; membership is still checked by its centre.
        let cropBottom=min(1,bottom+shortHeight*0.6)
        let pixels=CGRect(x:left*Double(cg.width),y:top*Double(cg.height),width:(right-left)*Double(cg.width),height:(cropBottom-top)*Double(cg.height)).integral
        guard let crop=cg.cropping(to:pixels)else{continue}
        let region=CGRect(x:pixels.minX/Double(cg.width),y:pixels.minY/Double(cg.height),width:pixels.width/Double(cg.width),height:pixels.height/Double(cg.height))
        let base=CIImage(cgImage:crop)
        // Unaffordable offers are red. Isolate chroma so red digits remain
        // legible against the neutral grey table, without changing geometry.
        let red=base.applyingFilter("CIColorMatrix",parameters:[
            "inputRVector":CIVector(x:1,y:-1,z:0,w:0),
            "inputGVector":CIVector(x:1,y:-1,z:0,w:0),
            "inputBVector":CIVector(x:1,y:-1,z:0,w:0)])
        var readings:[[Line]]=[]
        let variants=[base,base.applyingFilter("CIColorControls",parameters:[kCIInputContrastKey:2.0,kCIInputBrightnessKey:0.1,kCIInputSaturationKey:0]),base.applyingFilter("CIColorInvert"),red,red.applyingFilter("CIColorInvert")]
        for image in variants {
            let scaled=image.applyingFilter("CILanczosScaleTransform",parameters:[kCIInputScaleKey:4.0,kCIInputAspectRatioKey:1.0])
            if let enhanced=context.createCGImage(scaled,from:scaled.extent) {
                readings.append(try read(enhanced,region:region).filter{$0.confidence>=0.8 && number($0.text) != nil && inside($0)})
            }
        }
        let usable=readings.filter{!$0.isEmpty}
        guard usable.count>=2,usable.allSatisfy({$0.count==1}),
              let chosen=usable.first?.first,let value=number(chosen.text),
              usable.allSatisfy({number($0[0].text)==value}),
              originalValues.isEmpty || originalValues==Set([value])else{continue}
        lines.removeAll{inside($0)};lines.append(chosen)
    }
    // OCR silence is not evidence of an empty table: require uniform dark
    // pixels across three independent columns of its first rows as well.
    func blank(_ rect:CGRect)->Bool {
        let pixels=CGRect(x:rect.minX*Double(cg.width),y:rect.minY*Double(cg.height),width:rect.width*Double(cg.width),height:rect.height*Double(cg.height)).integral
        guard pixels.width>=8,pixels.height>=12,let crop=cg.cropping(to:pixels)else{return false}
        var bytes=[UInt8](repeating:0,count:crop.width*crop.height*4)
        guard let bitmap=CGContext(data:&bytes,width:crop.width,height:crop.height,bitsPerComponent:8,bytesPerRow:crop.width*4,space:CGColorSpaceCreateDeviceRGB(),bitmapInfo:CGImageAlphaInfo.premultipliedLast.rawValue)else{return false}
        bitmap.draw(crop,in:CGRect(x:0,y:0,width:crop.width,height:crop.height))
        for channel in 0..<3 {
            let values=stride(from:channel,to:bytes.count,by:4).map{Int(bytes[$0])}
            guard let low=values.min(),let high=values.max(),low>=25,high<=110,high-low<=5 else{return false}
        }
        return true
    }
    var emptySides:[String]=[]
    if let sell=label("selloffers"),let buy=label("buyoffers"),let end=label("createoffer") {
        for (side,start,stop) in [("sell_offer",sell,buy),("buy_offer",buy,end)] {
            let headings=priceHeaders.filter{$0.box.y>start.box.y && $0.box.y<stop.box.y}
            guard headings.count==1,let price=headings.first else{continue}
            let aligned=lines.filter{["name","amount","totalprice","endsat"].contains(normalized($0.text)) && $0.confidence>=0.8 && abs($0.box.y-price.box.y)<price.box.height*0.7}
            guard let name=aligned.first(where:{normalized($0.text)=="name"}),let amount=aligned.first(where:{normalized($0.text)=="amount"})else{continue}
            let bottom=aligned.reduce(price.box.y+price.box.height){max($0,$1.box.y+$1.box.height)}
            let top=bottom+price.box.height*0.75,height=min(price.box.height*5,stop.box.y-price.box.height*2-top)
            guard height>price.box.height*2 else{continue}
            let columns=[CGRect(x:name.box.x+0.005,y:top,width:max(0,amount.box.x-name.box.x-0.02),height:height),CGRect(x:amount.box.x+0.005,y:top,width:max(0,price.box.x-amount.box.x-0.02),height:height),CGRect(x:price.box.x+0.005,y:top,width:price.box.width*1.1,height:height)]
            if columns.allSatisfy({blank($0)}) {emptySides.append(side)}
        }
    }
    return Capture(width:cg.width,height:cg.height,lines:lines,empty_sides:emptySides)
}
guard CommandLine.arguments.count == 2 else { fputs("Uso: recognize <captura.png>\n",stderr);exit(2) }
do {
    let data=try JSONEncoder().encode(recognize(CommandLine.arguments[1]))
    FileHandle.standardOutput.write(data)
} catch { fputs("Falha na leitura: \(error.localizedDescription)\n",stderr);exit(1) }
