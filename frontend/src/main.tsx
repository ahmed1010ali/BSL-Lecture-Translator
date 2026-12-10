import React from 'react';
import ReactDOM from 'react-dom/client';
import App from './App';
import DatasetPage from './DatasetPage';
import MotionInspector from './MotionInspector';
import './styles.css';

const StudioPage = React.lazy(() => import('./StudioPage'));
const CaptureStudio = React.lazy(() => import('./CaptureStudio'));
const TranslationPlayground = React.lazy(() => import('./TranslationPlayground'));

ReactDOM.createRoot(document.getElementById('root')!).render(
  <React.StrictMode><React.Suspense fallback={<p role="status">Loading studio…</p>}>{window.location.pathname === '/translation' ? <TranslationPlayground /> : window.location.pathname === '/capture' ? <CaptureStudio /> : window.location.pathname === '/studio' ? <StudioPage /> : window.location.pathname === '/motion' ? <MotionInspector /> : window.location.pathname === '/datasets' ? <DatasetPage /> : <App />}</React.Suspense></React.StrictMode>,
);
