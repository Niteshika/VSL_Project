"use client"

import { useState } from "react"

const STAGES = [
  { key: "coordinator",    label: "Strategy Coordinator" },
  { key: "research",       label: "Research Agent" },
  { key: "audience_offer", label: "Audience & Offer Agent" },
  { key: "script",         label: "Script Agent" },
]

const STATUS = { idle: "idle", running: "running", done: "done", error: "error" }

export default function Home() {
  const [description, setDescription]   = useState("")
  const [script, setScript]             = useState("")
  const [error, setError]               = useState("")
  const [loading, setLoading]           = useState(false)
  const [copied, setCopied]             = useState(false)
  const [stageStatus, setStageStatus]   = useState({
    coordinator: STATUS.idle,
    research: STATUS.idle,
    audience_offer: STATUS.idle,
    script: STATUS.idle,
  })

  function resetStages() {
    setStageStatus({
      coordinator: STATUS.idle,
      research: STATUS.idle,
      audience_offer: STATUS.idle,
      script: STATUS.idle,
    })
  }

  function setStage(key, status) {
    setStageStatus((prev) => ({ ...prev, [key]: status }))
  }

  async function handleGenerate() {
    if (!description.trim()) return
    setLoading(true)
    setScript("")
    setError("")
    resetStages()

    // Kick off first stage immediately
    setStage("coordinator", STATUS.running)

    try {
      const response = await fetch("/api/generate", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ productDescription: description }),
      })

      // Handle non-streaming error responses
      const contentType = response.headers.get("content-type") || ""
      if (!response.ok || !contentType.includes("text/event-stream")) {
        const data = await response.json().catch(() => ({ error: "Unknown error." }))
        setError(data.error || "Pipeline failed.")
        setLoading(false)
        return
      }

      // Read the SSE stream
      const reader = response.body.getReader()
      const decoder = new TextDecoder()
      let buffer = ""

      while (true) {
        const { done, value } = await reader.read()
        if (done) break

        buffer += decoder.decode(value, { stream: true })
        const lines = buffer.split("\n")
        buffer = lines.pop() // keep incomplete last line

        for (const line of lines) {
          if (!line.startsWith("data: ")) continue
          try {
            const event = JSON.parse(line.slice(6))

            if (event.type === "stage_start") {
              setStage(event.stage, STATUS.running)
            } else if (event.type === "stage_complete") {
              setStage(event.stage, STATUS.done)
            } else if (event.type === "complete") {
              setScript(event.vsl_script)
              // Mark all remaining stages done
              STAGES.forEach((s) => setStage(s.key, STATUS.done))
            } else if (event.type === "error") {
              setError(event.message || "Pipeline error.")
            }
          } catch {
            // Malformed event — skip
          }
        }
      }
    } catch {
      setError("Network error — is the FastAPI server running on port 8000?")
    } finally {
      setLoading(false)
    }
  }

  async function handleCopy() {
    await navigator.clipboard.writeText(script)
    setCopied(true)
    setTimeout(() => setCopied(false), 2000)
  }

  return (
    <main style={styles.main}>
      <h1 style={styles.heading}>VSL Script Generator</h1>
      <p style={styles.subheading}>
        4-agent pipeline · Coordinator → Research → Audience & Offer → Script
      </p>

      {/* Input */}
      <div style={styles.card}>
        <label style={styles.label}>Product Description</label>
        <textarea
          style={styles.textarea}
          rows={6}
          placeholder="Describe your product — what it does, who it's for, key benefits and outcomes..."
          value={description}
          onChange={(e) => setDescription(e.target.value)}
          disabled={loading}
        />
        <button
          style={{
            ...styles.button,
            opacity: loading || !description.trim() ? 0.55 : 1,
            cursor: loading || !description.trim() ? "not-allowed" : "pointer",
          }}
          onClick={handleGenerate}
          disabled={loading || !description.trim()}
        >
          {loading ? "Generating..." : "Generate VSL Script"}
        </button>
      </div>

      {/* Stage tracker */}
      {loading && (
        <div style={styles.card}>
          <p style={styles.label}>Pipeline Progress</p>
          <div style={styles.stages}>
            {STAGES.map((stage, idx) => {
              const status = stageStatus[stage.key]
              return (
                <div key={stage.key} style={styles.stageRow}>
                  <div style={{ ...styles.stageIcon, ...stageIconStyle(status) }}>
                    {status === STATUS.done    ? "✓" :
                     status === STATUS.running ? "…" : idx + 1}
                  </div>
                  <div>
                    <div style={{
                      ...styles.stageName,
                      color: status === STATUS.running ? "#2563eb"
                           : status === STATUS.done    ? "#16a34a"
                           : "#9ca3af",
                      fontWeight: status === STATUS.running ? 600 : 400,
                    }}>
                      {stage.label}
                    </div>
                    <div style={styles.stageSubtext}>
                      {status === STATUS.running ? "Running..."
                       : status === STATUS.done   ? "Complete"
                       : "Waiting"}
                    </div>
                  </div>
                  {idx < STAGES.length - 1 && <div style={styles.connector} />}
                </div>
              )
            })}
          </div>
        </div>
      )}

      {/* Error */}
      {error && <div style={styles.error}>{error}</div>}

      {/* Output */}
      {script && (
        <div style={styles.card}>
          <div style={styles.scriptHeader}>
            <h2 style={styles.scriptTitle}>Generated VSL Script</h2>
            <button style={styles.copyButton} onClick={handleCopy}>
              {copied ? "Copied!" : "Copy Script"}
            </button>
          </div>
          <pre style={styles.scriptOutput}>{script}</pre>
        </div>
      )}
    </main>
  )
}

function stageIconStyle(status) {
  if (status === STATUS.done)    return { background: "#16a34a", color: "#fff" }
  if (status === STATUS.running) return { background: "#2563eb", color: "#fff" }
  return { background: "#e5e7eb", color: "#9ca3af" }
}

const styles = {
  main: {
    maxWidth: 780,
    margin: "0 auto",
    padding: "40px 20px",
    fontFamily: "-apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif",
    color: "#111",
  },
  heading: { fontSize: 28, fontWeight: 700, marginBottom: 6 },
  subheading: { fontSize: 13, color: "#6b7280", marginBottom: 32 },
  card: {
    background: "#fff",
    border: "1px solid #e5e7eb",
    borderRadius: 12,
    padding: 24,
    marginBottom: 20,
    boxShadow: "0 1px 4px rgba(0,0,0,0.05)",
  },
  label: { display: "block", fontWeight: 600, fontSize: 14, marginBottom: 10 },
  textarea: {
    width: "100%",
    padding: "12px",
    fontSize: 14,
    border: "1px solid #d1d5db",
    borderRadius: 8,
    resize: "vertical",
    boxSizing: "border-box",
    fontFamily: "inherit",
    lineHeight: 1.6,
    outline: "none",
  },
  button: {
    marginTop: 14,
    width: "100%",
    padding: "14px",
    background: "#2563eb",
    color: "#fff",
    border: "none",
    borderRadius: 8,
    fontSize: 15,
    fontWeight: 600,
  },
  stages: { display: "flex", flexDirection: "column", gap: 0 },
  stageRow: { display: "flex", alignItems: "flex-start", gap: 14, position: "relative", paddingBottom: 20 },
  stageIcon: {
    width: 32,
    height: 32,
    borderRadius: "50%",
    display: "flex",
    alignItems: "center",
    justifyContent: "center",
    fontSize: 13,
    fontWeight: 700,
    flexShrink: 0,
    transition: "all 0.3s",
  },
  stageName: { fontSize: 14, transition: "all 0.3s" },
  stageSubtext: { fontSize: 12, color: "#9ca3af", marginTop: 2 },
  connector: {
    position: "absolute",
    left: 15,
    top: 36,
    width: 2,
    height: 20,
    background: "#e5e7eb",
  },
  error: {
    background: "#fef2f2",
    border: "1px solid #fecaca",
    color: "#dc2626",
    padding: "12px 16px",
    borderRadius: 8,
    fontSize: 14,
    marginBottom: 20,
  },
  scriptHeader: {
    display: "flex",
    justifyContent: "space-between",
    alignItems: "center",
    marginBottom: 16,
  },
  scriptTitle: { fontSize: 17, fontWeight: 600, margin: 0 },
  copyButton: {
    padding: "8px 16px",
    background: "#f3f4f6",
    border: "1px solid #d1d5db",
    borderRadius: 6,
    fontSize: 13,
    fontWeight: 500,
    cursor: "pointer",
  },
  scriptOutput: {
    whiteSpace: "pre-wrap",
    fontSize: 14,
    lineHeight: 1.75,
    color: "#374151",
    margin: 0,
    fontFamily: "inherit",
  },
}
