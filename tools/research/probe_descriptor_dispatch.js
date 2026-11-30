// Passive, bounded observation of the static callback path in this exact build.
// Source: docs/evidence/entity-api-static-codex-20261127.md.
// Host must verify original SHA-256 before attachment.
const expectedName = "victory-image-b99f876b74d4a77f.dll";
const title = Process.enumerateModules().find(m => m.name === expectedName);
if (!title) throw new Error("Expected inspected title module");
const callRva = 0x1eddf9d;
const site = title.base.add(callRva);
const instruction = Instruction.parse(site);
if (instruction.toString() !== "call qword ptr [rcx + 0x10]")
    throw new Error("Callback call site differs: " + instruction);
// Frida cannot safely intercept the middle of this function. Observe the
// already identified registered callback entry points instead.
const callbackRvas = [0x4488cb0, 0x4488e30, 0x4488fe0, 0x4489190];
let calls = 0;
const threads = new Map();
const samples = [];
const started = Date.now();
const hooks = callbackRvas.map(rva => {
    const at = title.base.add(rva);
    if (Instruction.parse(at).toString() !== "push r14")
        throw new Error("Callback entry differs at " + rva.toString(16));
    return Interceptor.attach(at, {
        onEnter(args) {
            calls++;
            const key = this.threadId + ":" + rva.toString(16);
            threads.set(key, (threads.get(key) || 0) + 1);
            if (samples.length < 12) samples.push({elapsed_ms: Date.now() - started,
                thread: this.threadId, callback_rva: "0x" + rva.toString(16),
                arg0: args[0].toString(), arg1: args[1].toString()});
        },
    });
});
setTimeout(() => {
    hooks.forEach(h => h.detach());
    send({kind: "descriptor_callback_observation", pid: Process.id,
        call_rva: "0x1eddf9d", calls,
        threads: Array.from(threads, ([id, count]) => ({id, count})), samples,
        elapsed_ms: Date.now() - started, hook_detached: true,
        limits: "Only four registered callback entries; no script/native/entity semantics established"});
}, 8000);
