// Bounded control experiment at VIctory's own GameInput boundary.
// This changes right-stick X in returned PadState for 1.2 seconds, then detaches.
// It does not call a GTA native, change a vtable, or inject Windows keyboard input.
// Original game SHA-256 must be verified by the host before attaching:
// e95020b2fa4a721db3df59fdecf75621730ac559d8835252f6c3b658d5a08993
// ABI: victory-hle/src/modules/gameinput.rs: GameInputCreate, INPUT, READING,
// PadState (repr(C), u32 buttons + six f32 fields), reading_release.
// Import slot observed in docs/evidence/rea-pe-imports.json; runtime factory and
// reading interface observed in ev_a13319a53cd2b99e413016c2a6c14aff0aacc7554f694b02a3f87275d8fedf3d.
const title = Process.enumerateModules().find(module => module.name === "victory-image-b99f876b74d4a77f.dll");
if (!title) throw new Error("Expected exact inspected title cache image");
function requireRuntime(address) {
    const owner = Process.findModuleByAddress(address);
    if (!owner || owner.name.toLowerCase() !== "victory.exe") throw new Error("HLE method owner mismatch");
    return owner;
}
const factoryAddress = title.base.add(0x6793f10).readPointer();
requireRuntime(factoryAddress);
const objectOut = Memory.alloc(Process.pointerSize);
objectOut.writePointer(ptr(0));
const factory = new NativeFunction(factoryAddress, "int", ["pointer"], "win64");
if (factory(objectOut) !== 0) throw new Error("GameInputCreate failed");
const object = objectOut.readPointer();
if (object.isNull()) throw new Error("Null HLE input object");
const currentAddress = object.readPointer().add(0x20).readPointer();
requireRuntime(currentAddress);
const current = new NativeFunction(currentAddress, "int", ["pointer", "uint", "pointer", "pointer"], "win64");
const readingOut = Memory.alloc(Process.pointerSize);
readingOut.writePointer(ptr(0));
if (current(object, 0x40000, ptr(0), readingOut) !== 0) throw new Error("No current gamepad reading");
const reading = readingOut.readPointer();
if (reading.isNull()) throw new Error("Null HLE reading");
let method;
try {
    method = reading.readPointer().add(0xb0).readPointer();
    requireRuntime(method);
} finally {
    const releaseAddress = reading.readPointer().add(0x10).readPointer();
    requireRuntime(releaseAddress);
    new NativeFunction(releaseAddress, "uint", ["pointer"], "win64")(reading);
}
let observed = 0;
let applied = 0;
let firstApplied = null;
const threads = new Set();
const hook = Interceptor.attach(method, {
    onEnter(args) { this.output = args[1]; },
    onLeave(result) {
        if ((result.toUInt32() & 0xff) === 0 || this.output.isNull()) return;
        observed++;
        const now = Date.now();
        if (firstApplied === null) firstApplied = now;
        if (now - firstApplied >= 1200) return;
        this.output.add(20).writeFloat(0.65);
        threads.add(this.threadId);
        applied++;
    },
});
setTimeout(() => {
    hook.detach();
    send({kind: "hle_gamepad_control_probe_finished", pid: Process.id,
        observed, applied, field: "right_x", value: 0.65, maximum_hold_ms: 1200,
        threads: Array.from(threads), hook_detached: true,
        limits: "Modified returned HLE input only; camera/character response must be visually verified; no entity synchronization"});
}, 4000);
