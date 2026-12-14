// Explicit foreground-only Market controls. No process memory or background input.
import AppKit
import CoreGraphics
import Foundation

func fail(_ message: String) -> Never { fputs(message+"\n",stderr);exit(2) }
struct State: Codable { let pid: Int32; let bundle: String; let name: String; let x: Double; let y: Double; let width: Double; let height: Double; let mouseX: Double; let mouseY: Double }
func state() -> State {
 guard let app=NSWorkspace.shared.frontmostApplication else { fail("Nenhum aplicativo ativo.") }
 let name=app.localizedName ?? ""
 guard ["tibia","tibia client"].contains(name.lowercased()) else { fail("O Tibia precisa estar em primeiro plano.") }
 guard let windows=CGWindowListCopyWindowInfo([.optionOnScreenOnly,.excludeDesktopElements],kCGNullWindowID) as? [[String:Any]],
 let window=windows.first(where:{ ($0[kCGWindowOwnerPID as String] as? Int32)==app.processIdentifier && ($0[kCGWindowLayer as String] as? Int)==0 }),
 let bounds=window[kCGWindowBounds as String] as? [String:Double],
 let x=bounds["X"],let y=bounds["Y"],let width=bounds["Width"],let height=bounds["Height"],width>400,height>250,
 let mouse=CGEvent(source:nil)?.location else { fail("Janela do Tibia não reconhecida.") }
 return State(pid:app.processIdentifier,bundle:app.bundleIdentifier ?? "",name:name,x:x,y:y,width:width,height:height,mouseX:mouse.x,mouseY:mouse.y)
}
let args=Array(CommandLine.arguments.dropFirst())
guard let command=args.first else { fail("Comando ausente.") }
guard ["inspect","search","click","permissions"].contains(command) else { fail("Comando desconhecido.") }
if command=="permissions" {
 let permissions=["screen_capture":CGPreflightScreenCaptureAccess(),"accessibility":AXIsProcessTrusted()]
 FileHandle.standardOutput.write(try JSONEncoder().encode(permissions));exit(0)
}
let current=state()
if command=="inspect" { FileHandle.standardOutput.write(try JSONEncoder().encode(current));exit(0) }
guard args.count>=8,let pid=Int32(args[1]),pid==current.pid,let x=Double(args[2]),let y=Double(args[3]),x.isFinite,y.isFinite,
 x>=current.x,y>=current.y,x<current.x+current.width,y<current.y+current.height else { fail("Janela ou coordenadas alteradas. Recalibre.") }
let expected=args[4..<8].compactMap(Double.init)
guard expected.count==4,expected==[current.x,current.y,current.width,current.height] else { fail("Posição ou tamanho da janela alterados.") }
guard AXIsProcessTrusted() else { fail("Autorize Acessibilidade para o Terminal nas configurações do macOS.") }
func checkFocus(){ guard NSWorkspace.shared.frontmostApplication?.processIdentifier==pid else { fail("Foco perdido. Coleta interrompida.") } }
func key(_ code:CGKeyCode,_ down:Bool,_ flags:CGEventFlags=[]){ checkFocus();let event=CGEvent(keyboardEventSource:nil,virtualKey:code,keyDown:down);event?.flags=flags;event?.post(tap:.cghidEventTap) }
checkFocus()
let point=CGPoint(x:x,y:y)
for type in [CGEventType.leftMouseDown,.leftMouseUp] {
 checkFocus();CGEvent(mouseEventSource:nil,mouseType:type,mouseCursorPosition:point,mouseButton:.left)?.post(tap:.cghidEventTap)
 Thread.sleep(forTimeInterval:0.04)
}
if command=="search" {
 guard args.count==9,args[8].count<=100,args[8].allSatisfy({$0.isASCII && !$0.isNewline}) else { fail("Nome inválido.") }
 Thread.sleep(forTimeInterval:0.15)
 key(0,true,.maskCommand);Thread.sleep(forTimeInterval:0.04);key(0,false,.maskCommand)
 Thread.sleep(forTimeInterval:0.12)
 key(51,true);Thread.sleep(forTimeInterval:0.04);key(51,false)
 Thread.sleep(forTimeInterval:0.20)
 for character in args[8] {
  checkFocus();var units=Array(String(character).utf16)
  for down in [true,false] { checkFocus();let event=CGEvent(keyboardEventSource:nil,virtualKey:0,keyDown:down);units.withUnsafeMutableBufferPointer{event?.keyboardSetUnicodeString(stringLength:$0.count,unicodeString:$0.baseAddress)};event?.post(tap:.cghidEventTap)
   Thread.sleep(forTimeInterval:down ? 0.04 : 0.08)
  }
 }
} else if command != "click" { fail("Comando desconhecido.") }
