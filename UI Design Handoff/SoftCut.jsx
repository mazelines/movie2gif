// Direction 3b — "Soft Cut"
// Bold Cut, dialed down. Same paper bg + lime/coral DNA and the
// preview+file layout, but thin borders, soft blurred shadows, rounded
// corners, lighter type. Friendly, not shouty.

function SoftCut() {
  const sc = softCutStyles;
  const [preset, setPreset] = React.useState("STANDARD");
  const presets = [
    { name: "Small", spec: "360 / 10", est: "1–3MB" },
    { name: "Standard", spec: "480 / 12", est: "3–6MB" },
    { name: "High-Q", spec: "640 / 15", est: "6–10MB" },
    { name: "Original", spec: "원본 / 15", est: "Large" },
  ];

  return (
    <div style={sc.window}>
      {/* Title bar */}
      <div style={sc.titlebar}>
        <div style={sc.tbLeft}>
          <div style={sc.logoBox}>m2g</div>
          <span style={sc.tbName}>movie → gif</span>
        </div>
        <div style={sc.tbBtns}>
          <span style={sc.tbBtn}>–</span>
          <span style={sc.tbBtn}>□</span>
          <span style={{ ...sc.tbBtn, ...sc.tbClose }}>✕</span>
        </div>
      </div>

      <div style={sc.body}>
        {/* Big preview block */}
        <div style={sc.previewRow}>
          <div style={sc.preview}>
            <div style={sc.previewStripe} />
            <div style={sc.playBtn}>▶</div>
            <span style={sc.previewTag}>Preview</span>
            <span style={sc.previewTime}>0:05</span>
          </div>
          <div style={sc.filePanel}>
            <span style={sc.fileLabel}>FILE</span>
            <span style={sc.fileName}>screen-<br />recording.mp4</span>
            <div style={sc.statRow}><span style={sc.statK}>크기</span><span style={sc.statV}>1920×1080</span></div>
            <div style={sc.statRow}><span style={sc.statK}>길이</span><span style={sc.statV}>5.00s</span></div>
            <div style={sc.statRow}><span style={sc.statK}>FPS</span><span style={sc.statV}>30</span></div>
          </div>
        </div>

        {/* Presets */}
        <div style={sc.label}>프리셋</div>
        <div style={sc.presetRow}>
          {presets.map((p) => {
            const on = p.name === preset;
            return (
              <div key={p.name} onClick={() => setPreset(p.name)} style={{ ...sc.preset, ...(on ? sc.presetOn : {}) }}>
                <span style={{ ...sc.presetName, ...(on ? { color: INK2 } : {}) }}>{p.name}</span>
                <span style={sc.presetSpec}>{p.spec}</span>
                <span style={{ ...sc.presetEst, ...(on ? sc.presetEstOn : {}) }}>{p.est}</span>
              </div>
            );
          })}
        </div>

        {/* Trim */}
        <div style={sc.labelRow}>
          <span style={sc.label}>구간 트리밍</span>
          <span style={sc.labelVal}>0.00 → 4.30s</span>
        </div>
        <div style={sc.trim}>
          <div style={sc.trimTrack}>
            {Array.from({ length: 16 }).map((_, i) => (
              <div key={i} style={{ ...sc.frame, opacity: i >= 1 && i <= 13 ? 1 : 0.32 }} />
            ))}
            <div style={sc.trimSel} />
          </div>
          <div style={{ ...sc.handle, left: "5%" }} />
          <div style={{ ...sc.handle, left: "82%" }} />
        </div>

        {/* Options */}
        <div style={sc.optRow}>
          <div style={sc.opt}>
            <span style={sc.optK}>너비 (px)</span>
            <div style={sc.optBox}><span style={sc.optMinus}>−</span><span style={sc.optVal}>480</span><span style={sc.optPlus}>+</span></div>
          </div>
          <div style={sc.opt}>
            <span style={sc.optK}>FPS</span>
            <div style={sc.optBox}><span style={sc.optMinus}>−</span><span style={sc.optVal}>12</span><span style={sc.optPlus}>+</span></div>
          </div>
          <div style={sc.opt}>
            <span style={sc.optK}>디더링</span>
            <div style={{ ...sc.optBox, justifyContent: "space-between", padding: "0 12px" }}><span style={sc.optVal}>bayer:5</span><span style={sc.caret}>▾</span></div>
          </div>
        </div>

        {/* Output */}
        <div style={sc.outRow}>
          <span style={sc.outTag}>출력</span>
          <span style={sc.outPath}>…\Videos\screen-recording<b style={{ color: INK2 }}>.gif</b></span>
          <span style={sc.outBtn}>변경</span>
        </div>

        {/* Convert */}
        <div style={sc.actionRow}>
          <button style={sc.convert}>
            <span>GIF로 변환</span>
            <span style={sc.convArrow}>→</span>
          </button>
          <div style={sc.estBox}>
            <span style={sc.estK}>예상</span>
            <span style={sc.estV}>4.2MB</span>
          </div>
        </div>

        <div style={sc.footer}>
          <span style={sc.footMark}>●</span>
          <span style={sc.footText}>made by</span>
          <span style={sc.footLink}>MAZELINE</span>
        </div>
      </div>
    </div>
  );
}

const INK2 = "#2A2622";          // warm charcoal (was pure #0A0A0A)
const PAPER2 = "#F6F2EA";        // softer paper
const SURF2 = "#FFFFFF";
const LINE2 = "#E4DECF";         // hairline border
const LIME2 = "#CDE86A";         // muted lime
const LIMED2 = "#7C8A2E";        // lime text-on-paper
const CORAL2 = "#F47458";        // softer coral
const MUTE2 = "#9C9582";

const softCutStyles = {
  window: {
    width: 720, fontFamily: "'Archivo', system-ui, sans-serif",
    background: PAPER2, border: `1px solid ${LINE2}`, borderRadius: 16, overflow: "hidden",
    boxShadow: "0 24px 60px -24px rgba(42,38,34,0.4), 0 0 0 1px rgba(42,38,34,0.03)",
  },
  titlebar: {
    height: 46, background: SURF2, display: "flex", alignItems: "center",
    justifyContent: "space-between", padding: "0 14px", borderBottom: `1px solid ${LINE2}`,
  },
  tbLeft: { display: "flex", alignItems: "center", gap: 11 },
  logoBox: { background: LIME2, color: INK2, fontWeight: 800, fontSize: 12.5, padding: "4px 9px", borderRadius: 7, letterSpacing: "-0.01em" },
  tbName: { color: "#6E6857", fontWeight: 700, fontSize: 12.5, letterSpacing: "0.06em", whiteSpace: "nowrap" },
  tbBtns: { display: "flex", gap: 4 },
  tbBtn: { width: 26, height: 24, display: "flex", alignItems: "center", justifyContent: "center", color: MUTE2, fontWeight: 700, fontSize: 12, borderRadius: 6 },
  tbClose: { color: CORAL2 },

  body: { padding: "18px 20px 16px" },
  previewRow: { display: "flex", gap: 14, marginBottom: 22 },
  preview: {
    position: "relative", flex: 1, height: 152, background: "#322D28", borderRadius: 12,
    overflow: "hidden", display: "flex", alignItems: "center", justifyContent: "center",
  },
  previewStripe: {
    position: "absolute", inset: 0,
    background: "repeating-linear-gradient(45deg,rgba(255,255,255,0.025) 0 16px,transparent 16px 32px)",
  },
  playBtn: {
    position: "relative", width: 52, height: 52, borderRadius: "50%", background: LIME2, color: INK2,
    display: "flex", alignItems: "center", justifyContent: "center", fontSize: 17, paddingLeft: 3, fontWeight: 700,
    boxShadow: "0 6px 18px rgba(0,0,0,0.35)",
  },
  previewTag: { position: "absolute", top: 11, left: 11, background: "rgba(246,242,234,0.92)", color: INK2, fontWeight: 700, fontSize: 10.5, padding: "3px 9px", letterSpacing: "0.04em", borderRadius: 20 },
  previewTime: { position: "absolute", bottom: 11, right: 11, fontFamily: "'Space Mono', monospace", background: CORAL2, color: "#fff", fontWeight: 700, fontSize: 11, padding: "2px 8px", borderRadius: 20 },
  filePanel: { width: 200, background: SURF2, border: `1px solid ${LINE2}`, borderRadius: 12, padding: "13px 15px", display: "flex", flexDirection: "column", gap: 7 },
  fileLabel: { fontSize: 10, fontWeight: 800, color: MUTE2, letterSpacing: "0.12em" },
  fileName: { fontSize: 16.5, fontWeight: 800, color: INK2, lineHeight: 1.12, letterSpacing: "-0.02em", marginBottom: 5 },
  statRow: { display: "flex", justifyContent: "space-between", alignItems: "center", borderTop: `1px solid ${LINE2}`, paddingTop: 6 },
  statK: { fontSize: 11, fontWeight: 700, color: MUTE2, letterSpacing: "0.02em" },
  statV: { fontSize: 12.5, fontWeight: 700, color: INK2, fontFamily: "'Space Mono', monospace" },

  labelRow: { display: "flex", justifyContent: "space-between", alignItems: "baseline" },
  label: { fontSize: 11, fontWeight: 800, color: "#8A836F", letterSpacing: "0.1em", textTransform: "uppercase", marginBottom: 10, whiteSpace: "nowrap" },
  labelVal: { fontSize: 11.5, fontWeight: 700, color: CORAL2, fontFamily: "'Space Mono', monospace" },
  presetRow: { display: "flex", gap: 8, marginBottom: 22 },
  preset: { flex: 1, background: SURF2, border: `1px solid ${LINE2}`, borderRadius: 11, padding: "10px 11px", cursor: "pointer", display: "flex", flexDirection: "column", gap: 4 },
  presetOn: { borderColor: LIMED2, background: "#FBFCEF", boxShadow: "0 6px 16px -8px rgba(124,138,46,0.5)" },
  presetName: { fontSize: 13, fontWeight: 800, color: "#4A463C", letterSpacing: "-0.01em" },
  presetSpec: { fontSize: 10.5, fontWeight: 600, color: MUTE2, fontFamily: "'Space Mono', monospace", whiteSpace: "nowrap" },
  presetEst: { fontSize: 9.5, fontWeight: 700, alignSelf: "flex-start", background: "#F0ECE0", color: "#8A836F", padding: "2px 7px", borderRadius: 20, letterSpacing: "0.02em" },
  presetEstOn: { background: LIME2, color: LIMED2 },

  trim: { position: "relative", marginBottom: 22, height: 50 },
  trimTrack: { position: "relative", display: "flex", gap: 2, height: 50, border: `1px solid ${LINE2}`, borderRadius: 11, overflow: "hidden", background: SURF2, padding: 3 },
  frame: { flex: 1, borderRadius: 4, background: "linear-gradient(135deg,#4A463C,#6E6857)" },
  trimSel: { position: "absolute", top: 3, bottom: 3, left: "5%", width: "77%", border: `1.5px solid ${CORAL2}`, borderRadius: 7, background: "rgba(244,116,88,0.06)" },
  handle: { position: "absolute", top: 0, bottom: 0, width: 9, background: CORAL2, borderRadius: 5, boxShadow: "0 2px 8px rgba(244,116,88,0.5)" },

  optRow: { display: "flex", gap: 10, marginBottom: 18 },
  opt: { flex: 1, display: "flex", flexDirection: "column", gap: 7 },
  optK: { fontSize: 11, fontWeight: 700, color: "#8A836F" },
  optBox: { display: "flex", alignItems: "center", justifyContent: "space-between", height: 40, background: SURF2, border: `1px solid ${LINE2}`, borderRadius: 9 },
  optMinus: { width: 34, height: "100%", display: "flex", alignItems: "center", justifyContent: "center", fontWeight: 700, fontSize: 16, color: MUTE2 },
  optPlus: { width: 34, height: "100%", display: "flex", alignItems: "center", justifyContent: "center", fontWeight: 700, fontSize: 16, color: MUTE2 },
  optVal: { fontSize: 13.5, fontWeight: 700, color: INK2, fontFamily: "'Space Mono', monospace" },
  caret: { color: MUTE2, fontSize: 11 },

  outRow: { display: "flex", alignItems: "center", gap: 10, background: "#F0ECE0", border: `1px solid ${LINE2}`, borderRadius: 10, padding: "10px 13px", marginBottom: 16 },
  outTag: { fontSize: 10.5, fontWeight: 800, color: "#8A836F", letterSpacing: "0.06em" },
  outPath: { flex: 1, fontSize: 12, fontWeight: 600, color: MUTE2, fontFamily: "'Space Mono', monospace", whiteSpace: "nowrap", overflow: "hidden", textOverflow: "ellipsis" },
  outBtn: { fontSize: 11, fontWeight: 700, color: LIMED2, cursor: "pointer", letterSpacing: "0.02em" },

  actionRow: { display: "flex", gap: 12, marginBottom: 16 },
  convert: {
    flex: 1, height: 54, border: "none", borderRadius: 12, cursor: "pointer", background: CORAL2, color: "#fff",
    fontSize: 16, fontWeight: 800, fontFamily: "inherit", letterSpacing: "-0.01em",
    display: "flex", alignItems: "center", justifyContent: "center", gap: 10,
    boxShadow: "0 12px 28px -10px rgba(244,116,88,0.7)", whiteSpace: "nowrap",
  },
  convArrow: { fontSize: 19, fontWeight: 700 },
  estBox: { width: 110, background: SURF2, border: `1px solid ${LINE2}`, borderRadius: 12, display: "flex", flexDirection: "column", alignItems: "center", justifyContent: "center", gap: 1 },
  estK: { fontSize: 10, fontWeight: 700, color: MUTE2, letterSpacing: "0.04em" },
  estV: { fontSize: 17, fontWeight: 800, color: INK2, fontFamily: "'Space Mono', monospace" },

  footer: { display: "flex", alignItems: "center", gap: 8, justifyContent: "center", paddingTop: 4 },
  footMark: { color: LIME2, fontSize: 9 },
  footText: { fontSize: 10.5, fontWeight: 600, color: "#B4AD99", letterSpacing: "0.04em" },
  footLink: { fontSize: 10.5, fontWeight: 800, color: "#6E6857", letterSpacing: "0.1em", marginLeft: 4 },
};
