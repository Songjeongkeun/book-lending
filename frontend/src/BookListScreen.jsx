import { useCallback, useEffect, useState } from 'react'
import { ApiError, LIST_FAILED, SAVE_FAILED, borrowBook, listBooks, returnBook } from './api.js'

const NO_RESULT = '찾는 책이 없습니다'
const NAME_REQUIRED = '이름을 입력해 주세요'
const ALREADY_BORROWED = '이미 대여 중인 책입니다'

// SCR-001 도서 목록
export default function BookListScreen({ onRegister }) {
  const [books, setBooks] = useState([])
  const [query, setQuery] = useState('')
  const [appliedQuery, setAppliedQuery] = useState('')
  const [loaded, setLoaded] = useState(false)
  const [listError, setListError] = useState('')
  const [names, setNames] = useState({})
  const [messages, setMessages] = useState({})
  const [busyId, setBusyId] = useState(null)

  const load = useCallback(async (q) => {
    try {
      const data = await listBooks(q)
      setBooks(data.books)
      setListError('')
    } catch {
      setListError(LIST_FAILED)
    } finally {
      setLoaded(true)
    }
  }, [])

  useEffect(() => {
    load('')
  }, [load])

  const setMessage = (id, text) => setMessages((prev) => ({ ...prev, [id]: text }))
  const replaceBook = (updated) =>
    setBooks((prev) => prev.map((b) => (b.id === updated.id ? updated : b)))

  const handleSearch = (e) => {
    e.preventDefault()
    setAppliedQuery(query)
    load(query)
  }

  const handleBorrow = async (book) => {
    const name = (names[book.id] || '').trim()
    if (!name) {
      // 이름 미입력: 대여 기록을 저장하지 않고, 입력란은 그대로 둔다.
      setMessage(book.id, NAME_REQUIRED)
      return
    }
    setBusyId(book.id)
    try {
      const updated = await borrowBook(book.id, name)
      replaceBook(updated)
      setMessage(book.id, '')
      setNames((prev) => ({ ...prev, [book.id]: '' }))
    } catch (err) {
      if (err instanceof ApiError && err.status === 409) {
        setMessage(book.id, ALREADY_BORROWED)
        await load(appliedQuery) // 지금 상태를 다시 불러온다.
      } else if (err instanceof ApiError && err.status === 404) {
        setMessage(book.id, err.message)
        await load(appliedQuery)
      } else if (err instanceof ApiError && err.status === 422) {
        setMessage(book.id, err.message)
      } else {
        setMessage(book.id, SAVE_FAILED)
      }
    } finally {
      setBusyId(null)
    }
  }

  const handleReturn = async (book) => {
    setBusyId(book.id)
    try {
      const updated = await returnBook(book.id)
      replaceBook(updated)
      setMessage(book.id, '')
    } catch (err) {
      if (err instanceof ApiError && (err.status === 409 || err.status === 404)) {
        setMessage(book.id, err.message)
        await load(appliedQuery)
      } else {
        setMessage(book.id, SAVE_FAILED)
      }
    } finally {
      setBusyId(null)
    }
  }

  return (
    <section className="screen">
      <header className="screen-header">
        <h1>도서 목록</h1>
        <button type="button" className="primary" onClick={onRegister}>
          책 등록
        </button>
      </header>

      <form className="search" onSubmit={handleSearch}>
        <input
          type="text"
          aria-label="검색어 (책 제목)"
          placeholder="검색어 (책 제목)"
          value={query}
          onChange={(e) => setQuery(e.target.value)}
        />
        <button type="submit">검색</button>
      </form>

      {listError && (
        <p className="error" role="alert">
          {listError}
        </p>
      )}

      {loaded && !listError && books.length === 0 && <p className="empty">{NO_RESULT}</p>}

      <ul className="book-list">
        {books.map((book) => {
          const borrowed = book.status === '대여 중'
          return (
            <li key={book.id} className="book-row">
              <div className="book-main">
                <span className="book-title">{book.title}</span>
                <span className="book-author">{book.author || '-'}</span>
                <span className={borrowed ? 'badge badge-borrowed' : 'badge badge-available'}>
                  {book.status}
                </span>
              </div>

              {borrowed ? (
                <div className="book-actions">
                  <span className="borrower">{book.borrower_name}</span>
                  <span className="due">반납 예정일 {book.due_on}</span>
                  <button type="button" disabled={busyId === book.id} onClick={() => handleReturn(book)}>
                    반납
                  </button>
                </div>
              ) : (
                <div className="book-actions">
                  {/* 대여 가능 행: 이름을 입력하고 대여 버튼을 누르면 handleBorrow(book) 실행 */}
                  <input
                    type="text"
                    maxLength={20}
                    aria-label="빌리는 사람 이름 (필수, 20자 이하)"
                    placeholder="빌리는 사람 이름 (필수, 20자 이하)"
                    value={names[book.id] || ''}
                    onChange={(e) => setNames((prev) => ({ ...prev, [book.id]: e.target.value }))}
                  />
                  <button type="button" disabled={busyId === book.id} onClick={() => handleBorrow(book)}>
                    대여
                  </button>
                </div>
              )}

              {messages[book.id] && (
                <p className="error row-error" role="alert">
                  {messages[book.id]}
                </p>
              )}
            </li>
          )
        })}
      </ul>
    </section>
  )
}
