import React from 'react'
import ReactDOM from 'react-dom/client'
import App from './App'
import axios from 'axios'

axios.interceptors.response.use(response => response, error => {
  if (error.response?.status === 401) {
    window.location.assign('http://127.0.0.1:5000/login?client=react')
  }
  return Promise.reject(error)
})
import './index.css'
import './theme.css'

ReactDOM.createRoot(document.getElementById('root')).render(
  <React.StrictMode>
    <App />
  </React.StrictMode>,
)

