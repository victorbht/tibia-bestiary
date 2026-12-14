import Foundation
import Security
let args=Array(CommandLine.arguments.dropFirst())
func fail(_ message:String)->Never{fputs(message+"\n",stderr);exit(2)}
guard args.count==2,["read","store"].contains(args[0]) else{fail("Comando inválido.")}
let query:[String:Any]=[kSecClass as String:kSecClassGenericPassword,kSecAttrService as String:"com.tibiatracker.market-collector",kSecAttrAccount as String:args[1]]
if args[0]=="store" {
 let data=FileHandle.standardInput.readDataToEndOfFile()
 guard let token=String(data:data,encoding:.utf8),token.range(of:"^mkt_[A-Za-z0-9_-]{30,100}$",options:.regularExpression) != nil else{fail("Credencial inválida.")}
 var result=SecItemUpdate(query as CFDictionary,[kSecValueData as String:data] as CFDictionary)
 if result==errSecItemNotFound {var item=query;item[kSecValueData as String]=data;item[kSecAttrLabel as String]="Tibia Tracker · Coletor de mercado";result=SecItemAdd(item as CFDictionary,nil)}
 guard result==errSecSuccess else{fail("Não foi possível salvar a credencial no Chaves do macOS.")}
} else {
 var request=query;request[kSecReturnData as String]=true;request[kSecMatchLimit as String]=kSecMatchLimitOne
 var result:CFTypeRef?
 guard SecItemCopyMatching(request as CFDictionary,&result)==errSecSuccess,let data=result as? Data else{fail("Configure a credencial do coletor neste computador.")}
 FileHandle.standardOutput.write(data)
}
