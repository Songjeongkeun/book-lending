import { useState } from 'react'
import { ApiError, SAVE_FAILED, createBook } from './api.js'

const TITLE_REQUIRED = '제목을 입력해 주세요'

// SCR-002 도서 등록
export default function BookRegisterScreen({ onDone }) {
  const [title, setTitle] = useState('')
  const [author, setAuthor] = useState('')
  const [titleError, setTitleError] = useState('')
  const [authorError, setAuthorError] = useState('')
  const [saveError, setSaveError] = useState('')
  const [busy, setBusy] = useState(false)

  const handleSubmit = async (e) => {
    e.preventDefault()
    setTitleError('')
    setAuthorError('')
    setSaveError('')
    if (!title.trim()) {
      // 제목 미입력: 등록하지 않고, 입력한 저자는 그대로 유지한 채 제목을 다시 입력하게 한다.
      setTitleError(TITLE_REQUIRED)
      return
    }
    setBusy(true)
    try {
      await createBook(title.trim(), author.trim())
      onDone()
    } catch (err) {
      if (err instanceof ApiError && err.status === 422) {
        if (err.message.startsWith('저자')) setAuthorError(err.message)
        else setTitleError(err.message)
      } else {
        setSaveError(SAVE_FAILED)
      }
      setBusy(false)
    }
  }

  return (
    <section className="screen">
      <header className="screen-header">
        <h1>도서 등록</h1>
      </header>

      <form className="register-form" onSubmit={handleSubmit}>
        <label>
          <span>제목 (필수, 100자 이하)</span>
          <input
            type="text"
            maxLength={100}
            value={title}
            onChange={(e) => setTitle(e.target.value)}
            autoFocus
          />
        </label>
        {titleError && (
          <p className="error" role="alert">
            {titleError}
          </p>
        )}

        <label>
          <span>저자 (선택, 50자 이하)</span>
          <input
            type="text"
            maxLength={50}
            value={author}
            onChange={(e) => setAuthor(e.target.value)}
          />
        </label>
        {authorError && (
          <p className="error" role="alert">
            {authorError}
          </p>
        )}

        {saveError && (
          <p className="error" role="alert">
            {saveError}
          </p>
        )}

        <button type="submit" className="primary" disabled={busy}>
          등록
        </button>
      </form>
    </section>
  )
}
