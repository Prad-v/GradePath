import { Routes, Route } from 'react-router-dom'
import Home from './pages/Home'
import CourseView from './pages/CourseView'
import ConceptDetail from './pages/ConceptDetail'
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
      </Routes>
    </div>
  )
}

export default App

