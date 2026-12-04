import Foundation
import AVFoundation

func emit(_ object:[String:Any]) {
    let data = try! JSONSerialization.data(withJSONObject:object,options:[.sortedKeys])
    FileHandle.standardOutput.write(data); FileHandle.standardOutput.write(Data([10]))
}
if CommandLine.arguments.count != 2 { exit(2) }
if CommandLine.arguments[1] == "--check" {
    emit(["state":"available","permission":AVCaptureDevice.authorizationStatus(for:.audio).rawValue])
    exit(0) // Does not request permission or open an input.
}
let wait = DispatchSemaphore(value:0)
var permitted = false
AVCaptureDevice.requestAccess(for:.audio) { granted in permitted=granted; wait.signal() }
wait.wait()
if !permitted { emit(["state":"error","code":"MIC_PERMISSION_DENIED"]); exit(3) }
let url=URL(fileURLWithPath:CommandLine.arguments[1])
let settings:[String:Any] = [AVFormatIDKey:kAudioFormatLinearPCM,AVSampleRateKey:16000.0,
    AVNumberOfChannelsKey:1,AVLinearPCMBitDepthKey:16,AVLinearPCMIsFloatKey:false,AVLinearPCMIsBigEndianKey:false]
do {
    let recorder=try AVAudioRecorder(url:url,settings:settings)
    guard recorder.prepareToRecord(),recorder.record() else {
        emit(["state":"error","code":"MIC_FAILED"]);exit(4)
    }
    emit(["state":"recording","input":AVCaptureDevice.default(for:.audio)?.localizedName ?? "Default Mac input"])
    // Parent owns lifetime. EOF stops and finalizes rather than orphaning capture.
    _=readLine()
    recorder.stop()
    let handle=try FileHandle(forWritingTo:url);try handle.synchronize();try handle.close()
    emit(["state":"saved"])
} catch { emit(["state":"error","code":"MIC_FAILED"]);exit(4) }
