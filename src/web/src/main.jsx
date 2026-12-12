import React from 'react';
import ReactDOM from 'react-dom/client';
import App from './App.jsx';
import { preloadMarkdown } from './lib/markdown.jsx';
import './index.css';

const idle = window.requestIdleCallback || ((cb) => setTimeout(cb, 1500));
idle(preloadMarkdown);

class AppErrorBoundary extends React.Component {
  constructor(props) {
    super(props);
    this.state = { failed: false };
  }

  static getDerivedStateFromError() {
    return { failed: true };
  }

  componentDidCatch(error) {
    console.error('Agent UI crashed:', error);
  }

  render() {
    if (!this.state.failed) return this.props.children;
    return (
      <div role="alert" className="flex h-dvh flex-col items-center justify-center gap-4 bg-surface p-6 text-center text-on-surface">
        <p className="text-title-lg">A apărut o eroare neașteptată.</p>
        <p className="max-w-md text-body-md text-on-surface-variant">Conversațiile tale sunt salvate. Reîncarcă pagina pentru a continua.</p>
        <button
          type="button"
          onClick={() => window.location.reload()}
          className="h-10 rounded-full bg-primary px-6 text-label-lg text-on-primary"
        >
          Reîncarcă
        </button>
      </div>
    );
  }
}

ReactDOM.createRoot(document.getElementById('root')).render(
  <React.StrictMode>
    <AppErrorBoundary>
      <App />
    </AppErrorBoundary>
  </React.StrictMode>
);
