// Plays notes on sampled instruments (EXS, as GarageBand installs them)
// into a file, faster than they sound.
//
//   swiftc -O render.swift -o score-render && ./score-render score.json out.wav   (canon.py does this for you)
//
// score.json: {"seconds": 255, "tracks": [{"instrument": "/…/Grand Piano.exs",
//   "gain": -6, "pan": 0, "reverb": 20, "notes": [[at, length, note, velocity], …]}]}
import AVFoundation

struct Track: Decodable { let instrument: String; let gain: Float; let pan: Float; let reverb: Float; let notes: [[Double]] }
struct Score: Decodable { let seconds: Double; let tracks: [Track] }
struct Event { let at: Double; let on: Bool; let note: UInt8; let velocity: UInt8; let track: Int }

let args = CommandLine.arguments
let score = try JSONDecoder().decode(Score.self, from: Data(contentsOf: URL(fileURLWithPath: args[1])))
let engine = AVAudioEngine()
let format = AVAudioFormat(standardFormatWithSampleRate: 44100, channels: 2)!
try engine.enableManualRenderingMode(.offline, format: format, maximumFrameCount: 512)
let reverb = AVAudioUnitReverb()
reverb.loadFactoryPreset(.mediumHall)
reverb.wetDryMix = 100
engine.attach(reverb)
engine.connect(reverb, to: engine.mainMixerNode, format: format)
var samplers: [AVAudioUnitSampler] = []
var events: [Event] = []
for (i, t) in score.tracks.enumerated() {
    let s = AVAudioUnitSampler()
    engine.attach(s)
    // Dry to the mix, and a part of it to the one hall they all share.
    let dry = AVAudioMixerNode(), wet = AVAudioMixerNode()
    engine.attach(dry); engine.attach(wet)
    engine.connect(s, to: [AVAudioConnectionPoint(node: dry, bus: 0), AVAudioConnectionPoint(node: wet, bus: 0)], fromBus: 0, format: format)
    engine.connect(dry, to: engine.mainMixerNode, format: format)
    engine.connect(wet, to: reverb, format: format)
    dry.outputVolume = pow(10, t.gain / 20); dry.pan = t.pan
    wet.outputVolume = pow(10, t.gain / 20) * t.reverb / 100
    samplers.append(s)
    for n in t.notes {
        events.append(Event(at: n[0], on: true, note: UInt8(n[2]), velocity: UInt8(n[3]), track: i))
        events.append(Event(at: n[0] + n[1], on: false, note: UInt8(n[2]), velocity: 0, track: i))
    }
}
try engine.start()
for (i, t) in score.tracks.enumerated() {
    if t.instrument == "drums" {
        // The drums every Mac has: those GarageBand installs are not read by this sampler.
        try samplers[i].loadSoundBankInstrument(at: URL(fileURLWithPath: "/System/Library/Components/CoreAudio.component/Contents/Resources/gs_instruments.dls"), program: 0, bankMSB: 0x78, bankLSB: 0)
    } else {
        try samplers[i].loadInstrument(at: URL(fileURLWithPath: t.instrument))
    }
}
// A note let go before one struck at the same moment, so a repeated note sounds.
events.sort { $0.at != $1.at ? $0.at < $1.at : (!$0.on && $1.on) }
let file = try AVAudioFile(forWriting: URL(fileURLWithPath: args[2]), settings: [
    AVFormatIDKey: kAudioFormatLinearPCM, AVSampleRateKey: 44100, AVNumberOfChannelsKey: 2,
    AVLinearPCMBitDepthKey: 16, AVLinearPCMIsFloatKey: false])
let buffer = AVAudioPCMBuffer(pcmFormat: engine.manualRenderingFormat, frameCapacity: 512)!
let total = AVAudioFramePosition(score.seconds * 44100)
var next = 0
while engine.manualRenderingSampleTime < total {
    let now = Double(engine.manualRenderingSampleTime) / 44100
    while next < events.count && events[next].at < now + 512.0 / 44100 {
        let e = events[next]
        if e.on { samplers[e.track].startNote(e.note, withVelocity: e.velocity, onChannel: 0) }
        else { samplers[e.track].stopNote(e.note, onChannel: 0) }
        next += 1
    }
    let n = AVAudioFrameCount(min(512, total - engine.manualRenderingSampleTime))
    if try engine.renderOffline(n, to: buffer) == .success { try file.write(from: buffer) }
}
engine.stop()
print("rendered \(score.seconds) s, \(events.count / 2) notes")
