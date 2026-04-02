import { useCallback, useEffect, useMemo, useState } from 'react'
import { Link } from 'react-router-dom'
import { apiFetch, apiJson, clearTokens } from '../lib/api'
import { extractMissingQuestionIds, formatApiErrorBody, formatFieldErrors } from '../lib/onboardingErrors'
import type { MeUser, OnboardingSession, SessionQuestion } from '../types'

const MAX_PDF_BYTES = 1024 * 1024

function countFileAnswers(qs: SessionQuestion[]): number {
  return qs.filter((q) => q.type === 'FILE' && q.has_file).length
}

function QuestionStatusCell({
  q,
  pendingQuestionId,
}: {
  q: SessionQuestion
  pendingQuestionId: number | null
}) {
  const pending = pendingQuestionId === q.id

  if (q.type === 'YES_NO') {
    if (pending) {
      return (
        <span className="status-cell muted" aria-live="polite">
          Saving…
        </span>
      )
    }
    if (q.answer_boolean !== null) {
      return (
        <span className="status-cell ok" aria-live="polite">
          Saved
        </span>
      )
    }
    return <span className="status-cell muted">—</span>
  }

  if (pending) {
    return (
      <span className="status-cell muted" aria-live="polite">
        Uploading…
      </span>
    )
  }
  if (q.has_file) {
    const name = q.file_name?.trim() || 'document.pdf'
    return (
      <span className="status-cell ok" aria-live="polite">
        Uploaded: {name}
      </span>
    )
  }
  return <span className="status-cell muted">File expected</span>
}

export function OnboardingPage() {
  const [me, setMe] = useState<MeUser | null>(null)
  const [session, setSession] = useState<OnboardingSession | null>(null)
  const [loadError, setLoadError] = useState<string | null>(null)
  const [actionError, setActionError] = useState<string | null>(null)
  const [loading, setLoading] = useState(true)
  const [submitting, setSubmitting] = useState(false)
  const [pendingQuestionId, setPendingQuestionId] = useState<number | null>(null)
  const [highlightedQuestionIds, setHighlightedQuestionIds] = useState<number[]>([])

  const refresh = useCallback(async () => {
    setLoadError(null)
    try {
      const [meData, sess] = await Promise.all([
        apiJson<MeUser>('/users/me/'),
        apiJson<OnboardingSession>('/onboarding/session/'),
      ])
      setMe(meData)
      setSession(sess)
    } catch (e) {
      setLoadError(e instanceof Error ? e.message : 'Failed to load data')
      setMe(null)
      setSession(null)
    } finally {
      setLoading(false)
    }
  }, [])

  useEffect(() => {
    void refresh()
  }, [refresh])

  useEffect(() => {
    if (highlightedQuestionIds.length === 0) return
    const id = highlightedQuestionIds[0]
    document.querySelector(`[data-question-id="${id}"]`)?.scrollIntoView({ behavior: 'smooth', block: 'nearest' })
  }, [highlightedQuestionIds])

  const sortedQuestions = useMemo(
    () => (session?.questions ? [...session.questions].sort((a, b) => a.order - b.order || a.id - b.id) : []),
    [session],
  )

  async function saveYesNo(q: SessionQuestion, value: boolean) {
    if (!session || session.status !== 'IN_PROGRESS') return
    setActionError(null)
    setHighlightedQuestionIds((prev) => prev.filter((id) => id !== q.id))
    setPendingQuestionId(q.id)
    setSubmitting(true)
    try {
      const res = await apiFetch('/onboarding/session/answers/', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ question_id: q.id, answer_boolean: value }),
      })
      if (!res.ok) {
        const text = await res.text()
        throw new Error(text || res.statusText)
      }
      await refresh()
    } catch (e) {
      setActionError(e instanceof Error ? e.message : 'Failed to save answer')
    } finally {
      setPendingQuestionId(null)
      setSubmitting(false)
    }
  }

  async function saveFile(q: SessionQuestion, file: File) {
    if (!session || session.status !== 'IN_PROGRESS') return
    if (file.size > MAX_PDF_BYTES) {
      setActionError('File is larger than 1 MB')
      return
    }
    if (!file.name.toLowerCase().endsWith('.pdf')) {
      setActionError('PDF file is required')
      return
    }
    const maxPdf = session.max_pdf_files_per_session ?? 1
    const currentFiles = countFileAnswers(sortedQuestions)
    const replacing = q.has_file
    if (!replacing && currentFiles >= maxPdf) {
      setActionError(
        `This session already has ${maxPdf} PDF file(s). Replace an existing file to upload another one.`,
      )
      return
    }
    setActionError(null)
    setHighlightedQuestionIds((prev) => prev.filter((id) => id !== q.id))
    setPendingQuestionId(q.id)
    setSubmitting(true)
    try {
      const fd = new FormData()
      fd.set('question_id', String(q.id))
      fd.set('file', file)
      const res = await apiFetch('/onboarding/session/answers/', {
        method: 'POST',
        body: fd,
      })
      if (!res.ok) {
        const text = await res.text()
        let msg = text || res.statusText
        try {
          const data = JSON.parse(text) as unknown
          const field = formatFieldErrors(data)
          if (field) msg = field
          else msg = formatApiErrorBody(data, msg)
        } catch {
          /* raw text */
        }
        throw new Error(msg)
      }
      await refresh()
    } catch (e) {
      setActionError(e instanceof Error ? e.message : 'Failed to upload file')
    } finally {
      setPendingQuestionId(null)
      setSubmitting(false)
    }
  }

  async function completeWizard() {
    if (!session || session.status !== 'IN_PROGRESS') return
    setActionError(null)
    setHighlightedQuestionIds([])
    setSubmitting(true)
    try {
      const res = await apiFetch('/onboarding/session/complete/', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: '{}',
      })
      const text = await res.text()
      let data: unknown = {}
      try {
        data = text ? JSON.parse(text) : {}
      } catch {
        data = {}
      }
      if (!res.ok) {
        const ids = extractMissingQuestionIds(data)
        if (ids.length) setHighlightedQuestionIds(ids)
        const msg =
          formatFieldErrors(data) ||
          formatApiErrorBody(data, text || res.statusText || 'Failed to complete onboarding')
        setActionError(msg)
        return
      }
      const updated = data as OnboardingSession
      setSession(updated)
      setHighlightedQuestionIds([])
      await refresh()
    } catch (e) {
      setActionError(e instanceof Error ? e.message : 'Failed to complete onboarding')
    } finally {
      setSubmitting(false)
    }
  }

  function logout() {
    clearTokens()
    window.location.href = '/login'
  }

  if (loading) {
    return (
      <div className="panel">
        <p className="muted">Loading…</p>
      </div>
    )
  }

  if (loadError) {
    return (
      <div className="panel">
        <p className="error">{loadError}</p>
        <button type="button" onClick={() => void refresh()}>
          Try again
        </button>
        <p className="muted">
          <Link to="/login">Go to sign-in page</Link>
        </p>
      </div>
    )
  }

  return (
    <div className="panel wide">
      <header className="page-head">
        <div>
          <h1>Onboarding</h1>
          {me ? (
            <p className="muted">
              {me.email} · status: <strong>{me.status}</strong>
            </p>
          ) : null}
        </div>
        <button type="button" className="ghost" onClick={logout}>
          Sign out
        </button>
      </header>

      {me?.status === 'REJECTED' ? (
        <p className="notice warn">Your application was rejected. Contact support for details.</p>
      ) : null}

      {me?.status === 'PENDING_APPROVAL' && session?.status === 'COMPLETED' ? (
        <p className="notice">Thank you. Your onboarding was submitted for administrator review.</p>
      ) : null}

      {me?.status === 'ACTIVE' ? <p className="notice success">Account is active.</p> : null}

      {session && session.status === 'IN_PROGRESS' ? (
        <>
          <p className="muted">
            Questionnaire version: <strong>{session.version_label}</strong>. Valid until{' '}
            {new Date(session.expires_at).toLocaleDateString('en-US')}.
          </p>
          {actionError ? <p className="error">{actionError}</p> : null}
          <ul className="question-list">
            {sortedQuestions.map((q) => (
              <li
                key={q.id}
                data-question-id={q.id}
                className={
                  highlightedQuestionIds.includes(q.id) ? 'question-card question-card--highlight' : 'question-card'
                }
              >
                <div className="question-row">
                  <div className="question-main">
                    <p className="q-text">{q.question_text}</p>
                    <span className="badge">{q.type === 'YES_NO' ? 'Yes / No' : 'PDF up to 1 MB'}</span>
                    {q.type === 'YES_NO' ? (
                      <div className="row">
                        <button
                          type="button"
                          disabled={submitting}
                          className={q.answer_boolean === true ? 'active' : ''}
                          onClick={() => void saveYesNo(q, true)}
                        >
                          Yes
                        </button>
                        <button
                          type="button"
                          disabled={submitting}
                          className={q.answer_boolean === false ? 'active' : ''}
                          onClick={() => void saveYesNo(q, false)}
                        >
                          No
                        </button>
                      </div>
                    ) : (
                      <div className="file-row">
                        <div
                          className={
                            submitting
                              ? 'file-picker-field file-picker-field--disabled'
                              : 'file-picker-field'
                          }
                        >
                          <input
                            id={`onboard-file-${q.id}`}
                            type="file"
                            className="file-input-offscreen"
                            accept="application/pdf,.pdf,application/octet-stream"
                            disabled={submitting}
                            onChange={(ev) => {
                              const input = ev.currentTarget
                              const f = input.files?.[0]
                              if (!f) return
                              void saveFile(q, f).finally(() => {
                                input.value = ''
                              })
                            }}
                          />
                          <label htmlFor={`onboard-file-${q.id}`} className="file-picker-btn-label">
                            <span className="file-picker-btn">
                              {q.has_file ? 'Replace file' : 'Choose file'}
                            </span>
                          </label>
                        </div>
                      </div>
                    )}
                  </div>
                  <div className="question-status">
                    <QuestionStatusCell q={q} pendingQuestionId={pendingQuestionId} />
                  </div>
                </div>
              </li>
            ))}
          </ul>
          <div className="footer-actions">
            <button type="button" className="primary" disabled={submitting} onClick={() => void completeWizard()}>
              Complete and submit for review
            </button>
          </div>
        </>
      ) : null}

      {session && session.status === 'COMPLETED' && me?.status === 'REGISTERED' ? (
        <p className="muted">Session is marked completed; refresh or sign in again if status did not update.</p>
      ) : null}
    </div>
  )
}
