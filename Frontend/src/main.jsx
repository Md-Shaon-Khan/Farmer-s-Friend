// Frontend/src/main.jsx
import React from 'react';
import ReactDOM from 'react-dom/client';
import { BrowserRouter } from 'react-router-dom';
import App from './App.jsx';

import './styles/globals.css';
import './styles/layout.css';
import './styles/home.css';
import './styles/disease.css';
import './styles/classify.css';
import './styles/chat.css';
import "./cursor-glow.js";
import "./hero-words.js";

ReactDOM.createRoot(document.getElementById('root')).render(
  <React.StrictMode>
    <BrowserRouter>
      <App />
    </BrowserRouter>
  </React.StrictMode>
);