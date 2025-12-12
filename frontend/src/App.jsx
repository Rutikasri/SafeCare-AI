import { useEffect, useState, useRef } from "react"
import { fetchEvents, ackEvent } from "./api"
import "./index.css"

function App() {
  const [events, setEvents] = useState([])
  const [imageKey, setImageKey] = useState(Date.now())

  const audioRef = useRef(null)
  const lastAlertEventIdRef = useRef(null)
  const userInteractedRef = useRef(false)

  const loadEvents = async () => {
    const data = await fetchEvents()
    const reversed = [...data].reverse()
    setEvents(reversed)

    if (data.length > 0) {
      const newest = data[data.length - 1] // latest event (original order)

      if (
        newest.id !== lastAlertEventIdRef.current &&
        newest.status === "active"
      ) {
        lastAlertEventIdRef.current = newest.id

        // Play sound automatically if user has interacted at least once
        if (userInteractedRef.current && audioRef.current) {
          audioRef.current
            .play()
            .catch((e) => console.log("Audio play failed:", e))
        }

        const typeText = newest.type === "fall" ? "FALL" : "WANDERING"
        const msg =
          typeText === "FALL"
            ? `⚠ FALL DETECTED in ${newest.room}.\nPlease check the patient immediately.`
            : `⚠ PATIENT WANDERING DETECTED in ${newest.room}.\nPlease assist the patient.`

        alert(msg)
      }
    }
  }

  useEffect(() => {
    loadEvents()
    const interval = setInterval(loadEvents, 2000)
    return () => clearInterval(interval)
  }, [])

  useEffect(() => {
    const interval = setInterval(() => {
      setImageKey(Date.now())
    }, 500)
    return () => clearInterval(interval)
  }, [])

  const handleAck = async (id) => {
    await ackEvent(id)
    await loadEvents()
  }

  // mark that user interacted (any click in the app area)
  const handleUserClick = () => {
    userInteractedRef.current = true
  }

  return (
    <div className="app" onClick={handleUserClick}>
      <audio ref={audioRef} src="/alert.mp3" preload="auto" />

      <h1 className="title">SafeCare AI Dashboard</h1>
      <p className="subtitle">
        AI-based, privacy-aware patient monitoring (Falls & Wandering)
      </p>

      <div className="dashboard">
        {/* LEFT: VIDEO */}
        <div className="card card-left">
          <h2 className="card-title">Live View</h2>
          <div className="video-wrapper">
            <img
              key={imageKey}
              src={`http://localhost:8000/frame?ts=${imageKey}`}
              alt="Live"
              className="video-image"
            />
          </div>
          <p className="note">
            Demo: Stand / lie down quickly (fall) or move out of the marked bed
            area (wandering) to trigger alerts.
          </p>
        </div>

        {/* RIGHT: ALERTS */}
        <div className="card card-right">
          <div className="card-header">
            <h2 className="card-title">Alerts</h2>
            <button onClick={loadEvents} className="button-secondary">
              Refresh
            </button>
          </div>

          <div className="alerts-list">
            {events.length === 0 && (
              <div className="no-alerts">No incidents detected yet.</div>
            )}

            {events.map((e) => (
              <div key={e.id} className="alert-item">
                <div className="alert-main">
                  <div className="alert-title-row">
                    <span className="alert-title">
                      {e.type === "fall" ? "Fall Detected" : "Wandering Detected"}
                    </span>
                    <span
                      className={
                        "alert-status " +
                        (e.status === "active"
                          ? "status-active"
                          : "status-ack")
                      }
                    >
                      {e.status}
                    </span>
                  </div>
                  <div className="alert-meta">
                    Room: {e.room} • Time: {e.timestamp}
                  </div>
                  <div className="alert-meta">
                    Confidence: {(e.confidence * 100).toFixed(0)}%
                  </div>
                </div>
                {e.status === "active" && (
                  <button
                    onClick={() => handleAck(e.id)}
                    className="button-primary"
                  >
                    Acknowledge
                  </button>
                )}
              </div>
            ))}
          </div>
        </div>
      </div>
    </div>
  )
}

export default App
