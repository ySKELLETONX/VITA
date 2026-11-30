// REA/Frida instrumentation probe; never calls an engine function or changes entities.
// Host must verify original EXE SHA-256 before attaching:
// e95020b2fa4a721db3df59fdecf75621730ac559d8835252f6c3b658d5a08993
// Candidate selected from VIctory victory-loader/src/frame_rate.rs and checked
// against runtime disassembly (ev_bc681063fe9cb4b905a75d77f1c3516762d558ea72bdd61aef44e169bbf5a8fb).
// Installing Interceptor temporarily changes executable memory, then detaches.
const expectedModule = "victory-image-b99f876b74d4a77f.dll";
const matches = Process.enumerateModules().filter(module => module.name === expectedModule);
if (matches.length !== 1) throw new Error("Expected exactly one matching title module");
const image = matches[0];
const targetRva = 0x22264d0;
const target = image.base.add(targetRva);
let cursor = target;
for (const expected of ["push rsi", "push rdi", "push rbx", "sub rsp, 0x70"]) {
    const instruction = Instruction.parse(cursor);
    if (instruction.toString() !== expected) throw new Error("Candidate entry differs from observed build");
    cursor = instruction.next;
}
const started = Date.now();
const threads = new Map();
let calls = 0;
let completed = 0;
let stack = null;
function inTitle(address) {
    return address.compare(image.base) >= 0 && address.compare(image.base.add(image.size)) < 0;
}
const hook = Interceptor.attach(target, {
    onEnter() {
        calls++;
        threads.set(this.threadId, (threads.get(this.threadId) || 0) + 1);
        if (stack === null) {
            stack = Thread.backtrace(this.context, Backtracer.ACCURATE).slice(0, 20).map(address => ({
                address: address.toString(), title_rva: inTitle(address) ? address.sub(image.base).toString() : null,
            }));
        }
    },
    onLeave() { completed++; },
});
let samples = 0;
const timer = setInterval(() => {
    const at = image.base.add(0xa943788);
    send({kind: "simulation_timer_candidate_sample", elapsed_ms: Date.now() - started,
        calls, completed, threads: Array.from(threads, ([id, count]) => ({id, count})),
        timer: {time0: at.readU32(), time1: at.add(4).readU32(),
            step_seconds: at.add(12).readFloat(), step_ms: at.add(16).readU32()},
        game_thread_semantics_verified: false});
    if (++samples >= 6) {
        clearInterval(timer);
        hook.detach();
        send({kind: "simulation_timer_probe_finished", pid: Process.id,
            target_rva: "0x22264d0", calls, completed, elapsed_ms: Date.now() - started,
            first_stack: stack, hook_detached: true,
            limits: "Observed calls and timer progress only; spawn/despawn ABI and thread safety remain unknown"});
    }
}, 1000);
