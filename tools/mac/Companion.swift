import Cocoa
import WebKit

final class Companion: NSObject, NSApplicationDelegate, WKNavigationDelegate, WKUIDelegate, WKDownloadDelegate, NSWindowDelegate {
    var window: NSWindow!
    var dashboardFrame: NSRect?
    var web: WKWebView!
    var server: Process?
    var log: FileHandle?
    var attempts = 0
    let port = Int(ProcessInfo.processInfo.environment["ABVX_COMPANION_PORT"] ?? "18765") ?? 18765
    var captureStarted = false
    func applicationDidFinishLaunching(_ notification: Notification) {
        NSApp.setActivationPolicy(.regular)
        let menu = NSMenu(); let item = NSMenuItem(); menu.addItem(item)
        let submenu = NSMenu(); submenu.addItem(withTitle: "Quit Cardputer Companion", action: #selector(NSApplication.terminate(_:)), keyEquivalent: "q"); item.submenu = submenu; NSApp.mainMenu = menu
        window = NSWindow(contentRect: NSRect(x: 0, y: 0, width: ProcessInfo.processInfo.environment["ABVX_CAPTURE_ROOT"] == nil ? 780 : 1280, height: ProcessInfo.processInfo.environment["ABVX_CAPTURE_ROOT"] == nil ? 405 : 720), styleMask: [.titled,.closable,.miniaturizable,.resizable], backing: .buffered, defer: false)
        window.title = "Cardputer Companion"; window.contentMinSize = NSSize(width: 540, height: 400)
        window.delegate = self
        let config = WKWebViewConfiguration()
        config.mediaTypesRequiringUserActionForPlayback = []
        web = WKWebView(frame: .zero, configuration: config); web.navigationDelegate = self; web.uiDelegate = self; window.contentView = web
        window.center(); window.makeKeyAndOrderFront(nil); NSApp.activate(ignoringOtherApps: true)
        web.loadHTMLString("<html><body style='font:12px monospace;padding:14px;background:#111;color:#0f0'><h2>Cardputer Companion</h2><p>Starting application…</p></body></html>", baseURL:nil)
        start()
    }
    func start() {
        guard let resources = Bundle.main.resourceURL,
              let python = Bundle.main.object(forInfoDictionaryKey:"ABVxPython") as? String else { fail("Python was not found. Reinstall Companion."); return }
        let fm = FileManager.default
        let support = fm.homeDirectoryForCurrentUser.appendingPathComponent("Library/Application Support/ABVx Companion")
        do {
            try fm.createDirectory(at:support,withIntermediateDirectories:true)
            let logfile = support.appendingPathComponent("desktop.log")
            if !fm.fileExists(atPath:logfile.path) { fm.createFile(atPath:logfile.path,contents:nil) }
            log = try FileHandle(forWritingTo:logfile);log?.seekToEndOfFile()
            let process = Process();process.executableURL = URL(fileURLWithPath:python)
            process.arguments = [resources.appendingPathComponent("abvx_companion_app.py").path,"--no-open","--port",String(port)]
            var env = ProcessInfo.processInfo.environment
            env["PATH"] = "/opt/homebrew/bin:/usr/local/bin:/usr/bin:/bin:/usr/sbin:/sbin"
            if let project = Bundle.main.object(forInfoDictionaryKey:"ABVxProjectRoot") as? String { env["ABVX_PROJECT_ROOT"] = project }
            env["PYTHONUNBUFFERED"] = "1"
            env["PYTHONDONTWRITEBYTECODE"] = "1"
            process.environment=env;process.currentDirectoryURL=resources
            process.standardOutput=log;process.standardError=log
            server=process;try process.run();waitForServer()
        } catch { fail("Could not start the service: \(error.localizedDescription)") }
    }
    func waitForServer() {
        guard server?.isRunning == true else {fail("Service did not start. Port 18765 may be in use. See Library/Application Support/ABVx Companion/desktop.log");return}
        var request=URLRequest(url:URL(string:"http://127.0.0.1:\(port)/api/status")!);request.timeoutInterval=2
        URLSession.shared.dataTask(with:request){data,response,error in DispatchQueue.main.async {
            if let response=response as? HTTPURLResponse,response.statusCode==200, let data=data,
               let status=(try? JSONSerialization.jsonObject(with:data)) as? [String:Any], status["usb_ports"] != nil {
                self.web.load(URLRequest(url:URL(string:"http://127.0.0.1:\(self.port)/")!))
            } else {self.attempts+=1;if self.attempts<20{DispatchQueue.main.asyncAfter(deadline:.now()+0.5){self.waitForServer()}}else{self.fail("Service is not responding. Close the application and retry.")}}
        }}.resume()
    }
    func fail(_ message:String) {
        let alert=NSAlert();alert.messageText="Companion did not start";alert.informativeText=message;alert.runModal()
    }
    func applicationShouldTerminateAfterLastWindowClosed(_ sender:NSApplication)->Bool {true}
    func windowShouldClose(_ sender:NSWindow)->Bool {NSApp.terminate(nil);return false}
    func applicationShouldTerminate(_ sender:NSApplication)->NSApplication.TerminateReply {
        guard server?.isRunning == true else{return .terminateNow}
        var request=URLRequest(url:URL(string:"http://127.0.0.1:\(port)/api/status")!);request.timeoutInterval=3
        URLSession.shared.dataTask(with:request){data,_,_ in DispatchQueue.main.async {
            guard let data=data,let result=(try? JSONSerialization.jsonObject(with:data)) as? [String:Any],let job=result["job"] as? [String:Any],let state=job["state"] as? String else {
                let a=NSAlert();a.messageText="Could not determine operation status";a.informativeText="The application will stay open to avoid interrupting file writes.";a.runModal();sender.reply(toApplicationShouldTerminate:false);return
            }
            if state.uppercased()=="RUNNING" {let a=NSAlert();a.messageText="Wait for the operation to finish";a.informativeText="Closing now could interrupt file transfer.";a.runModal();sender.reply(toApplicationShouldTerminate:false)}
            else{self.server?.terminate();sender.reply(toApplicationShouldTerminate:true)}
        }}.resume();return .terminateLater
    }
    // Explicit, local review capture of this app's own WebKit surface only.
    func webView(_ webView:WKWebView,didFinish navigation:WKNavigation!) {
        if ProcessInfo.processInfo.environment["ABVX_CAPTURE_ROOT"] == nil,
           let url=webView.url, url.host=="127.0.0.1", !window.styleMask.contains(.fullScreen) {
            if url.path=="/" || url.path.isEmpty {
                if let original=dashboardFrame {
                    window.setFrame(original, display:true)
                    dashboardFrame=nil
                }
            } else if url.path.hasPrefix("/emulator") || url.path.hasPrefix("/studio") {
                if dashboardFrame == nil { dashboardFrame=window.frame }
                let visible=window.screen?.visibleFrame ?? window.frame
                let height=min(visible.height, max(window.frame.height,url.path.hasPrefix("/studio") ? 790 : 630))
                let width=min(visible.width,max(window.frame.width,920))
                let frame=NSRect(x:min(max(visible.minX,window.frame.midX-width/2),visible.maxX-width),
                                 y:min(max(visible.minY,window.frame.maxY-height),visible.maxY-height),
                                 width:width,height:height)
                window.setFrame(frame, display:true)
            }
        }
        guard !captureStarted,webView.url?.path == "/",
              let destination=ProcessInfo.processInfo.environment["ABVX_CAPTURE_ROOT"] else{return}
        captureStarted=true
        let root=URL(fileURLWithPath:destination,isDirectory:true)
        guard !FileManager.default.fileExists(atPath:root.path) else{return}
        do {try FileManager.default.createDirectory(at:root,withIntermediateDirectories:false)}catch{return}
        let began=Date();var frame=0;var actions=Set<Int>();var rows=[[String:Any]]();var pixels=[Int]()
        func tick() {
            let elapsed=Date().timeIntervalSince(began)
            if elapsed>12 {
                let manifest:[String:Any]=["kind":"native_companion_webkit_capture","physical":false,"seconds":elapsed,"frames":rows,"canvas":pixels,"css":[1280,720],"ui":"English","audio":"none"]
                if let data=try? JSONSerialization.data(withJSONObject:manifest,options:[.prettyPrinted,.sortedKeys]) {try? data.write(to:root.appendingPathComponent("capture.json"))};return
            }
            for (at,script) in [(3,"document.getElementById('refreshBtn').click()"),(6,"document.querySelector('#simpleCompanion > details').open=true;document.getElementById('simpleExtra').scrollIntoView()"),(9,"window.scrollTo(0,0)")] where elapsed>=Double(at) && !actions.contains(at) {actions.insert(at);webView.evaluateJavaScript(script,completionHandler:nil)}
            let config=WKSnapshotConfiguration();config.snapshotWidth=960
            webView.takeSnapshot(with:config){image,error in
                if let image=image,let tiff=image.tiffRepresentation,let rep=NSBitmapImageRep(data:tiff),let png=rep.representation(using:.png,properties:[:]) {
                    pixels=[rep.pixelsWide,rep.pixelsHigh]
                    let name=String(format:"%06d.png",frame);try? png.write(to:root.appendingPathComponent(name));rows.append(["file":name,"at":elapsed]);frame+=1
                }
                DispatchQueue.main.asyncAfter(deadline:.now()+0.12){tick()}
            }
        }
        DispatchQueue.main.asyncAfter(deadline:.now()+1){tick()}
    }
    func webView(_ webView:WKWebView,decidePolicyFor navigationAction:WKNavigationAction,decisionHandler:@escaping(WKNavigationActionPolicy)->Void){
        guard let url=navigationAction.request.url else{decisionHandler(.cancel);return}
        let local = (url.scheme=="http" && url.host=="127.0.0.1" && url.port==port)
        let localBlob = url.absoluteString.hasPrefix("blob:http://127.0.0.1:\(port)/")
        if (local || localBlob) && navigationAction.shouldPerformDownload {decisionHandler(.download)}
        else if url.scheme=="about" || local || localBlob {decisionHandler(.allow)}else{decisionHandler(.cancel)}
    }
    func webView(_ webView:WKWebView,navigationAction:WKNavigationAction,didBecome download:WKDownload){download.delegate=self}
    func webView(_ webView:WKWebView,navigationResponse:WKNavigationResponse,didBecome download:WKDownload){download.delegate=self}
    func download(_ download:WKDownload,decideDestinationUsing response:URLResponse,suggestedFilename:String,completionHandler:@escaping(URL?)->Void){
        let panel=NSSavePanel();panel.title="Save Companion export"
        panel.nameFieldStringValue=(suggestedFilename as NSString).lastPathComponent;panel.canCreateDirectories=true
        panel.beginSheetModal(for:window){answer in completionHandler(answer == .OK ? panel.url : nil)}
    }
    func webView(_ webView:WKWebView,runOpenPanelWith parameters:WKOpenPanelParameters,initiatedByFrame frame:WKFrameInfo,completionHandler:@escaping([URL]?)->Void){
        let panel=NSOpenPanel();panel.canChooseDirectories=false;panel.canChooseFiles=true;panel.allowsMultipleSelection=parameters.allowsMultipleSelection
        panel.beginSheetModal(for:window){answer in completionHandler(answer == .OK ? panel.urls : nil)}
    }
}
let app=NSApplication.shared
let delegate=Companion();app.delegate=delegate;app.run()
