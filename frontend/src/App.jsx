import { useMemo, useState, useEffect } from 'react'

const sampleTranscript = `Okay team, we decided to move deployment to AWS this quarter. John will finish frontend by Friday. Sarah should review the copy by Monday. The main goal is to ship the dashboard and reduce manual follow-up work.`

const apiBase = import.meta.env.VITE_API_BASE_URL || 'http://localhost:8000'

function App() {
  const [transcript, setTranscript] = useState(sampleTranscript)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')
  const [result, setResult] = useState(null)

  const [meetings, setMeetings] = useState([])
  const [selectedMeeting, setSelectedMeeting] = useState(null)

  const actionItems = useMemo(() => result?.action_items ?? [], [result])

  useEffect(() => {
    fetch(`${apiBase}/meetings`)
      .then((r) => r.json())
      .then((data) => setMeetings(data || []))
      .catch(() => setMeetings([]))
  }, [])

  async function handleGenerate(event) {
    event.preventDefault()
    setLoading(true)
    setError('')

    try {
      const response = await fetch(`${apiBase}/meeting`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({ transcript }),
      })

      if (!response.ok) {
        const payload = await response.json().catch(() => ({}))
        throw new Error(payload.detail || 'Failed to generate meeting notes')
      }

      const data = await response.json()
      setResult(data)
      // refresh meetings list
      fetch(`${apiBase}/meetings`).then((r) => r.json()).then((d) => setMeetings(d || []))
    } catch (requestError) {
      setError(requestError.message)
    } finally {
      setLoading(false)
    }
  }

  async function loadMeetingDetail(id) {
    setLoading(true)
    try {
      const resp = await fetch(`${apiBase}/meetings/${id}`)
      const data = await resp.json()
      setSelectedMeeting(data)
    } catch (e) {
      setError('Failed to load meeting')
    } finally {
      setLoading(false)
    }
  }

  return (
    <main className="app-shell">
      <section className="hero-card">
        <div className="hero-copy">
          <p className="eyebrow">MeetMind AI</p>
          <h1>Turn conversations into decisions.</h1>
          <p className="subheading">
            Paste a transcript, generate structured notes, and turn meeting noise into clear next steps.
          </p>

          <div style={{marginTop:16}}>
            <h3>Saved meetings</h3>
            <div style={{maxHeight:160, overflow:'auto'}}>
              {meetings.length === 0 ? (
                <div className="muted">No meetings saved yet.</div>
              ) : (
                <ul>
                  {meetings.map((m) => (
                    <li key={m.id} style={{cursor:'pointer'}} onClick={() => loadMeetingDetail(m.id)}>
                      <strong>{m.title || 'Untitled'}</strong> · {new Date(m.created_at).toLocaleString()}
                    </li>
                  ))}
                </ul>
              )}
            </div>
            {selectedMeeting ? (
              <div style={{marginTop:12, padding:8, border:'1px solid #eee', borderRadius:6}}>
                <h4>Selected meeting</h4>
                <div style={{marginBottom:8}}><strong>{selectedMeeting.title || 'Untitled'}</strong></div>
                <div style={{fontSize:13, color:'#666'}}>{new Date(selectedMeeting.created_at).toLocaleString()}</div>
                <div style={{marginTop:8}}>
                  <button className="secondary-button" onClick={() => setSelectedMeeting(null)}>Close</button>
                </div>
              </div>
            ) : null}
          </div>
        </div>

        <form className="input-panel" onSubmit={handleGenerate}>
          <label htmlFor="transcript">Meeting transcript</label>
          <textarea
            id="transcript"
            value={transcript}
            onChange={(event) => setTranscript(event.target.value)}
            placeholder="Paste your meeting transcript here..."
            rows={12}
          />

          <div className="actions-row">
            <button type="button" className="secondary-button" onClick={() => setTranscript(sampleTranscript)}>
              Load sample
            </button>
            <button type="submit" className="primary-button" disabled={loading || !transcript.trim()}>
              {loading ? 'Generating...' : 'Generate Notes'}
            </button>
          </div>

          {error ? <p className="error-banner">{error}</p> : null}
        </form>
      </section>

      <section className="results-grid">
        <article className="result-card span-2">
          <h2>Summary</h2>
          <p>{(selectedMeeting && selectedMeeting.summary) || result?.summary || 'Your meeting summary will appear here.'}</p>
        </article>

        <article className="result-card">
          <h2>Decisions</h2>
          <ul>
            {((selectedMeeting && selectedMeeting.decisions) || result?.decisions || ['Decisions extracted from the transcript will appear here.']).map((item, index) => (
              <li key={`${item}-${index}`}>{item}</li>
            ))}
          </ul>
        </article>

        <article className="result-card">
          <h2>Action Items</h2>
          <ul>
            {((selectedMeeting && selectedMeeting.action_items) || actionItems).length > 0
              ? ((selectedMeeting && selectedMeeting.action_items) || actionItems).map((item, index) => (
                  <li key={`${item.task || item}-${index}`}>
                    <strong>{item.person || item.assignee || 'Unassigned'}:</strong> {item.task || item.task_description}
                    {item.deadline ? ` · Due ${item.deadline}` : ''}
                  </li>
                ))
              : 'Action items extracted from the transcript will appear here.'}
          </ul>
        </article>

        <article className="result-card">
          <h2>Deadlines</h2>
          <ul>
            {((selectedMeeting && selectedMeeting.deadlines) || (result?.deadlines || [])).length
              ? ((selectedMeeting && selectedMeeting.deadlines) || result.deadlines).map((item, index) => (
                  <li key={`${item}-${index}`}>{item}</li>
                ))
              : 'Detected deadlines will appear here.'}
          </ul>
        </article>

        <article className="result-card span-2">
          <h2>Follow-Up Email</h2>
          <p className="email-subject">Subject: {(selectedMeeting && selectedMeeting.follow_up_email?.subject) || result?.follow_up_email?.subject || 'Meeting Follow-Up'}</p>
          <pre className="email-body">{(selectedMeeting && selectedMeeting.follow_up_email?.body) || result?.follow_up_email?.body || 'Generated follow-up email will appear here.'}</pre>
        </article>
      </section>

      {selectedMeeting ? (
        <section style={{marginTop:16}}>
          <div className="result-card span-3">
            <h2>Full Transcript</h2>
            <pre style={{whiteSpace:'pre-wrap', maxHeight:240, overflow:'auto'}}>{selectedMeeting.transcript || selectedMeeting.cleaned_transcript || 'No transcript available.'}</pre>
          </div>
        </section>
      ) : null}
    </main>
  )
}

export default App
