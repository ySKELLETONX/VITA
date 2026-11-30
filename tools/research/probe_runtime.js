// Read-only Frida probe for the exact VIctory cache image observed on 2026-11-27.
// Load with REA load_frida_script(source_kind=file) on the selected victory PID.
// Original EXE SHA-256 must be checked by the host before attaching:
// e95020b2fa4a721db3df59fdecf75621730ac559d8835252f6c3b658d5a08993
// Cache module name identifies BLAKE3 prefix only, not an independent hash check.
// No NativeFunction, Interceptor, memory writes, or engine calls are performed.
const expected = "victory-image-b99f876b74d4a77f.dll";
const candidates = Process.enumerateModules().filter(module => module.name === expected);
if (candidates.length !== 1) {
    throw new Error(`Expected one exact title module; observed ${candidates.length}`);
}
const title = candidates[0];
if (title.base.readU16() !== 0x5a4d) throw new Error("Missing PE DOS header");
const peOffset = title.base.add(0x3c).readU32();
if (peOffset + 24 > title.size) throw new Error("Invalid PE offset");
const pe = title.base.add(peOffset);
if (pe.readU32() !== 0x4550) throw new Error("Missing PE signature");
const count = pe.add(6).readU16();
const optionalSize = pe.add(20).readU16();
if (count > 96 || peOffset + 24 + optionalSize + count * 40 > title.size) {
    throw new Error("Invalid section table");
}
const sections = [];
for (let index = 0; index < count; index++) {
    const section = pe.add(24 + optionalSize + index * 40);
    const bytes = new Uint8Array(section.readByteArray(8));
    const end = bytes.indexOf(0);
    const name = String.fromCharCode(...bytes.slice(0, end < 0 ? 8 : end));
    const rva = section.add(12).readU32();
    const size = section.add(8).readU32();
    if (rva + size > title.size) throw new Error("Section outside mapped module");
    sections.push({name, rva, size});
}
send({kind: "mapped_title", pid: Process.id, platform: Process.platform,
      architecture: Process.arch, module: title.name, base: title.base.toString(),
      mapped_size: title.size, sections});
const rdata = sections.find(section => section.name === ".rdata");
if (!rdata || rdata.size > 16 * 1024 * 1024) throw new Error("Unexpected .rdata bounds");
for (const needle of ["ScriptStore", "ScriptSaveBlock", "PLAYER_PED_ID", "CREATE_PED",
                      "GET_ENTITY_COORDS", "SET_ENTITY_COORDS", "scrThread", "airport"]) {
    const pattern = Array.from(needle, char => char.charCodeAt(0).toString(16).padStart(2, "0")).join(" ");
    const matches = Memory.scanSync(title.base.add(rdata.rva), rdata.size, pattern);
    send({kind: "bounded_string_search", needle, section: ".rdata", count: matches.length,
          rvas: matches.slice(0, 16).map(match => match.address.sub(title.base).toString()),
          truncated: matches.length > 16});
}
