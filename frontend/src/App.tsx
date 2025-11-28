import { Routes, Route } from 'react-router-dom'
import Home from './pages/Home'
import CourseView from './pages/CourseView'
import ConceptDetail from './pages/ConceptDetail'
import Settings from './pages/Settings'
import './App.css'

function App() {
  return (
    <div className="App">
      <Routes>
        <Route path="/" element={<Home />} />
        <Route path="/course/:board/:grade/:subject" element={<CourseView />} />
        <Route
          path="/concept/:board/:grade/:subject/:chapter/:concept"
          element={<ConceptDetail />}
        />
        <Route path="/settings" element={<Settings />} />
      </Routes>
    </div>
  )
}

export default App

