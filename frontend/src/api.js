export const SAVE_FAILED = '저장하지 못했습니다. 다시 시도해 주세요'
export const LIST_FAILED = '목록을 불러오지 못했습니다. 다시 시도해 주세요'

export class ApiError extends Error {
  constructor(status, message) {
    super(message)
    this.status = status
  }
}

async function request(method, path, body) {
  let res
  try {
    res = await fetch(path, {
      method,
      headers: body !== undefined ? { 'Content-Type': 'application/json' } : undefined,
      body: body !== undefined ? JSON.stringify(body) : undefined,
    })
  } catch {
    // 네트워크 오류: status 0
    throw new ApiError(0, SAVE_FAILED)
  }
  let data = null
  try {
    data = await res.json()
  } catch {
    data = null
  }
  if (!res.ok) {
    const detail = data && typeof data.detail === 'string' ? data.detail : null
    throw new ApiError(res.status, detail ?? SAVE_FAILED)
  }
  return data
}

export function listBooks(q) {
  const query = q && q.trim() ? `?q=${encodeURIComponent(q.trim())}` : ''
  return request('GET', `/api/books${query}`)
}

export function createBook(title, author) {
  return request('POST', '/api/books', { title, author: author === '' ? null : author })
}

export function borrowBook(bookId, borrowerName) {
  return request('POST', `/api/books/${bookId}/loans`, { borrower_name: borrowerName })
}

export function returnBook(bookId) {
  return request('POST', `/api/books/${bookId}/return`)
}
