import { useState } from 'react'
import BookListScreen from './BookListScreen.jsx'
import BookRegisterScreen from './BookRegisterScreen.jsx'

// 라우터 라이브러리 없이 상태로 화면을 전환한다. (SCR-001 도서 목록 / SCR-002 도서 등록)
export default function App() {
  const [screen, setScreen] = useState('list')

  return (
    <div className="page">
      {screen === 'list' ? (
        <BookListScreen onRegister={() => setScreen('register')} />
      ) : (
        <BookRegisterScreen onDone={() => setScreen('list')} />
      )}
    </div>
  )
}
